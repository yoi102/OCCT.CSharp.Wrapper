# 生产交付与候选包

本页描述生产交付入口。本机生成、构建、打包和本地包消费已获授权。win-x64 与 linux-x64 工具锁均已实际采集；当前最新 MIT 候选为 **`8.0.1-preview.28`**（D197，2026-12-30–31，双基线 `net6.0;netstandard2.0` + 统一 `occt/native/` 原生子目录部署：`win-x64` 桌面 `p113`/`cp113-01`/`mtfm113-01`/`s113-01`/`ui113-03`/严格 `REGEN-01` 与 `win-x64` GLES `g87`/`c87-02`/`c87-netfx-01` 全通过，`linux-x64` `lp43` 与跨 RID 比对完成、`lc43-01` 部分通过待补 `lc43-02`），历史候选 `preview.27`/`preview.26`/`preview.25`/`preview.24`/`preview.1` 保留不变。具体运行、失败修复、REGEN-01 与各层证据见 progress.md 与 project-state.json；工具锁、本机矩阵与不可变候选不能替代干净系统、CI、签名或公共发布。

## 工具身份与源码输入

`versions/toolchain.lock.json` 继续保存历史 Bootstrap 工具版本和官方归档 SHA-256。生产构建还要求目标机器的完整工具描述文件以及 `versions/production/<rid>.lock.json`。win-x64 的实际锁已冻结；其他 RID 未采集。模板见 versions/tool-descriptor.windows.example.json 和 versions/tool-descriptor.unix.example.json；模板中的 REPLACE 是必须替换的路径/信息，不是可运行配置。

工具描述文件放本机明确位置，包含 Python、Clang、SWIG、CMake、Ninja、dotnet 和编译器的绝对路径、版本查询参数、匹配的 SWIG library、SDK 根目录以及 ABI。Windows 另列 link、rc、mt；Unix 另列 C 编译器。INCLUDE/LIB/SDKROOT 等只从描述文件读入，不继承其他开发 shell 的编译器覆盖；Windows 的 SDK supplement 也须列入 SDK 根及 LIB。

每个工具、include/lib 路径和额外 PATH 目录必须位于声明的 SDK 根内。SDK 指纹包含 bin、头文件、库和内部链接；不遗漏编译器相邻 DLL。SDK 链接不得越出其根，必要时选择其物理共同根。版本文本和路径身份归一化到逻辑 SDK 名，便于不同安装路径复现；系统库和 OS 兼容性仍需目标系统验收。不要将 token、密码或环境变量全集放入描述文件。

生产工具执行环境使用基础 OS/用户/locale/TLS 白名单，编译器/SDK 值只由 descriptor 添加；PATH 仅含声明工具/额外目录和 OS 基础工具目录。不会继承外部 DefineConstants、MSBuildSDKsPath、compiler flags、LD/DYLD 或 .NET startup hook 等覆盖。每 run 独立 NuGet/HTTP cache 和 DOTNET_CLI_HOME，关闭共享编译/server。该环境已用于本机生产尝试；它本身不证明干净机器或可复现构建通过。

本机验证已获授权，采集命令为：

```powershell
& <Python绝对路径> ./tools/delivery.py capture-tools `
  --descriptor <本机完整描述文件.json> `
  --occt-source external/OCCT-b8f597c677811d1f9f4d8a97f5ae2825c0353a42 `
  --output reports/toolchains/<新的采集ID>
```

此命令调用工具版本查询并读取 SDK/源码哈希，不自动冻结。检查实际采集结果后，将 toolchain.observed.json 复制到对应生产锁，只将 status 改为 frozen，并记录版本选择。frozen 表示输入已选定，仍不表示兼容性已通过。后续构建比较工具、SDK、环境身份与锁；OCCT 源码必须同时匹配生产锁以及官方已锁归档的每个文件。源目录不能夹杂生成文件或手改上游源码。

更新 Clang、SWIG library、SDK、编译器、ABI 选项或 OCCT 版本时重新采集，在新 run 中构建。不得让 CI 自动接受新哈希或浮动安装 latest。

## 构建入口

Windows 的 build.ps1 和 Unix 的 build.sh 共用 generator/occtwrap/production.py；只构建本机 RID，目前不做交叉编译。`Generate` 会先构建并安装 OCCT，再进行 Clang 索引和 SWIG；`Build` 追加两侧编译；`Pack` 追加原生依赖扫描、打包和实际 nupkg 内容检查。三个动作都不会自动运行消费者、UI 或发布。

```powershell
./build.ps1 -Profile Production -Modules All -Action Pack `
  -Python <Python绝对路径> -ToolDescriptor <本机描述文件.json> `
  -ToolchainLock versions/production/win-x64.lock.json -RunId <新的run-id>
```

```sh
OCCTWRAP_PYTHON=/absolute/python3 sh ./build.sh \
  --descriptor /absolute/target-tools.json \
  --tool-lock versions/production/linux-x64.lock.json \
  --run-id unique-linux-run --action Pack
```

生产不再接受单独 `-Clang` 作为完整工具组。旧 Generate-Production/Prepare-Packages 是历史分步入口；使用统一 driver 产生可追溯候选，不混接旧目录的产物。

默认配置为 generator/config/production.json。GLES 隔离验证使用 `-ProductionConfig generator/config/production-gles.json`，或直接向 tools/production.py/build.sh 传入 `--config generator/config/production-gles.json`。两种后端的运行目录/feed 必须独立，不能混装同版本的不同 ABI 产物；托管契约兼容性和最终公共包组织仍未验证。入口构建生成 All 图中的准确项目集合。

每次使用新的 run ID。报告写入 reports/runs/<id>；OCCT、native、managed、NuGet cache、生成快照及 feed 分别放 artifacts/production/<rid>/<id>。失败保留本轮文件，修复后用新 ID 重试。共享生成树只允许一个生产写入进程；意外中止留下 production-write.lock 时先查对应 PID 和 run 的真实状态，确认已退出后再处理锁，不能靠文件年龄推断进程结束。

生成后的程序集依赖和 friend 声明写入 generated plan，源码 csproj 不随构建重写。构建使用该次生成快照，不能读取后一次的共享生成目录。开始/结束均记录作者源码指纹；构建中修改源码会使候选失败。ABI 指纹包含 RID、实际工具链、源码和统一 Wrapper 版本。

## 二进制与包检查

`binary.py` 从实际文件读取 PE imports/delay imports、ELF64 NEEDED/SONAME/RPATH、Mach-O64 load commands/install name。架构必须等于 RID，依赖必须由当前包组或显式 OS/CRT 前置条件解释；包的传递依赖必须到达原生文件拥有者。未知第三方导入会失败，不从本机 PATH 自动补 DLL。Linux 包内依赖使用 $ORIGIN，macOS 使用 @rpath/@loader_path；不允许开发机绝对路径。当前只支持小端 ELF64 和单架构小端 Mach-O64，fat/universal 图像会被拒绝。

`delivery.inspect_feed` 再读取实际 nupkg，检查当前配置的完整产品包组（9 包布局：7 产品包 + `Essentials` + `All`）、统一版本、精确依赖、双目标框架资产（`lib/net6.0/` 与 `lib/netstandard2.0/`，`OCCT.Wrapper.Modeling` 的 `netstandard2.0` 仅依赖 `System.Memory 4.5.5`）、统一 `native/<rid>/` 原生资产目录（禁止残留 `runtimes/` 展平路径，运行时清单指向 `occt/native/<file>`，D197）、共享 `contentFiles/any/any/occt/`、双份 `build/` 与 `buildTransitive/` `.targets`、指定 RID、manifest/实际资产哈希、唯一运行时归属、`.nuspec` 中 `<license type="file">licenses/LICENSE_MIT.txt</license>` 与 `<icon>icon.png</icon>` 声明、有效 PNG 图标 `icon.png`、全部许可证/声明文件（`LICENSE_MIT.txt`、`LICENSE_LGPL_21.txt`、`OCCT_LGPL_EXCEPTION.txt`、`THIRD-PARTY-NOTICES.md`）及 All 无重复资产。静态扫描不证明实际加载、Linux 符号最低版本、CRT 已安装或干净机器可用。

## 消费资产来源

tools/Test-ProductionConsumers.ps1 接受 `-BuildRun <成功Pack的报告目录> -Feed <同一feed>`，或 `-MergedCandidate <多RID候选目录>`，两组互斥；同时要求 Python 绝对路径、新的 RunDir 和实际错架构 DLL。版本从输入证据读取，显式 Version 不同则失败。参数见 [开发交付索引](development-deliverables.md)。每种 publish 模式在启动消费者前调用 tools/Inspect-ConsumerAssets.py，使用实际生产 config/plan 或合包证据重新检查原始和复制 feed，再比较以下文件：

依赖框架的部署先以 `--collect-continuously` 运行一遍（约一分钟，Windows 与 Unix 相同）：除扫描外的全部用例执行期间，另一线程不停回收并终结，原生侧仍在使用却没有保活的代理会在用例中途被终结。结果在 `framework-dependent.collecting.results.json`，任一用例失败即矩阵失败；它不参与成员归因。

- project.assets.json：只有指定目标框架（`.NET 6–11`、`netstandard2.0/2.1` 或 `.NET Framework 4.6.2–4.8.1`）、RID（或 `.NET Framework` 无 RID）和隔离缓存，没有源码项目或未允许的额外包，compile/runtime/native/build 选择与包一致。
- packages.lock.json 与缓存：统一版本、SHA-512、依赖图，缓存中的完整 nupkg 与 feed 的 SHA-256 相同；解包后的托管/native/资源/targets 也逐文件比对。
- publish 与 .deps.json（现代 `.NET`）或输出目录（`.NET Framework`）：包组/依赖/RID 与资产选择一致，每个部署文件匹配包内哈希，全部原生桥接/Toolkit/第三方库与 `DRAWEXE` 均位于 `occt/native/` 且应用根目录零原生库泄漏，资源/清单没有多余或缺失项，没有混入其他 OCCT 文件。

Windows 多目标框架消费编排入口为 `tools/Test-MultiTfmConsumers.py`，在单次隔离驱动中依次验证 `.NET 6.0`–`11.0`（含 6 版 `Viewer.Wpf` 构建溯源）、`tests/NetStandard.Consumer`（`netstandard2.0` 在 `net48` 与 `net10.0` 双宿主实跑）及 `tests/NetFramework.Consumer`（`net462`/`net472`/`net48`/`net481` 无 RID 自动部署、`net48` 显式 `-r win-x64`、7 项负向场景与 `PlatformTarget=x86` MSBuild 拦截）。

消费者源码可以来自较新的独立副本。原 feed 始终按 Pack 命令记录的工作目录解析，并核对 run 的原位置、源码指纹及打包时的 package-inspection；不会把消费脚本所在目录当作原构建根目录。显式传入 Inspect-ConsumerAssets.py 的 --workspace 时，该值必须等于原构建根。

`tools/Test-ProductionSamples.py --build-run <成功Pack报告目录> --descriptor <实际工具描述> --output <新的工作缓存输出目录>` 复制实际示例工程与 Common 源码，使用严格包源映射和独立缓存还原/发布五个示例。每个示例按候选依赖图选择完整传递包组并复核缓存与部署哈希；三个命令行示例实际运行，MeshExport 同时读取 ModelingStep 的 STEP 输出。WPF 只编译/发布，不自动启动 UI。Windows 宿主的 net10.0-windows7.0 必须显式提供给来源检查，产品包继续只有 lib/net10.0。实际结果见 progress；新增入口不等于已通过运行。

多 RID 输入使用 --merged-candidate 与显式 --rid；原单 RID 输入使用 --build-run。合包会核对共同源码、所选托管 DLL 与元数据证据及各 RID ABI，随后检查缓存中全部 native 资产；portable target 包含所有 RID 的 runtimeTargets，RID target 和 publish/deps 仅包含所选 native。Windows/Unix 负例保留 schema 2 外层，仅改动当前 RID。合包命令与边界见 [平台矩阵](platforms.md)。schema 2 合成规则与清单场景已通过；真实多 RID 合包、Unix 运行仍未执行。当前 win-x64 单 RID 包矩阵已通过，不能据此替代其他分支。

脚本使用本地 Directory.Build.props/targets 隔离祖先工程配置，禁用 fallback 包目录，并在已有锁文件时执行 locked restore。资源在 nuspec 中明确为 None 且禁用 NuGet 自动复制，由包 targets 复制到 occt 目录；来源检查同时检查该选择，避免资源进入编译输入。publish 使用 --no-restore，发布后确认资产和锁输入未变化。每个模式单独保存 asset-provenance.json 和命令日志；检查失败会阻止程序运行并保留报告。p14 的两个模式均通过来源检查、41 个业务场景和 2 个部署/加载检查，另有 7 个部署负例通过；干净机器仍未运行。

## 不可覆盖的本地候选

```powershell
& <Python绝对路径> ./tools/delivery.py candidate `
  --run reports/runs/<成功Pack的ID> --output artifacts/candidates/<新的候选ID>
```

要求同一 run 的 Pack 已完成且作者源码没有变化。输出包含 feed、源码快照、报告副本、实际包检查、candidate.json 和 checksums.json。输出目录存在即失败，复制后复核哈希；失败记录保留。checksums.json 不包含自身，避免循环指纹。候选保留未运行的 runtime/consumer/clean-system/reproducibility 状态；另行运行的报告不得通过人工把 candidate 的 not_run 改为 passed 冒充生成时已通过。

Build/Pack 使用 tools/ManagedContract：以独立输出编译该工具，再只读检查每个实际模块程序集（同时校验 `net6.0` 的裸 P/Invoke 库名与 `netstandard2.0` 的 `.dll` `NativeLibraryName`），生成 `managed-contract.json` 与 `managed-contract-netstandard2.0.json`。候选要求报告存在，并复制与 generated-files.json 哈希匹配的生成 C#/managed props 到 managed-inputs；不把生成的 C++ 移到公共托管快照。p14 全模块元数据检查和不可变候选整理已完成；真实跨 RID 比较已在 `preview.24`/`preview.25`/`preview.26`/`preview.28` 上完成并确认平台差异（见 [平台矩阵](platforms.md)）。

复现比较入口：

```powershell
& <Python绝对路径> ./tools/delivery.py compare-generation `
  --left artifacts/production/win-x64/<run-a>/generated `
  --right artifacts/production/win-x64/<run-b>/generated `
  --output reports/reproduction/<新的比较ID>
```

逐字节比较 C#、C++、生成 props 和 modules.cmake，不删除有差异的代码。比较本身不能证明独立生成；必须同时保留两次工具/源码锁和生成命令。2026-12-24 在 `8.0.1-preview.24`（`p105` vs `r105`）中发现 `modules.cmake` 嵌入 50 处运行目录包含路径；2026-12-25（D194，`8.0.1-preview.25`）已将其改为 `${WRAPPER_OCCT_INSTALL_ROOT}` / `${WRAPPER_OCCT_BUILD_ROOT}` / `${CMAKE_SOURCE_DIR}` 变量，实测 `p106` vs `r106`（`regen-compare-p106-r106`）返回 `exit 0`、`status=passed`，15,579 / 15,579 个文件（含 `modules.cmake`）逐字节零差异，证据归档于 `reports/d194-20261225/`。当前不宣称二进制可重复构建。

## 手动 CI 与发布边界

.github/workflows/production-candidate.yml 仅有 workflow_dispatch，没有 push/PR/schedule。使用带 `[self-hosted, Windows, X64, occt-wrapper]` 标签的 Windows x64 专用 runner、外置工具描述文件和已冻结生产锁；Action 固定到已核实 commit，checkout 不保留仓库凭据，该文件不会创建 runner、GitHub release 或公共 feed。

workflow 支持显式输入 `action`（`Generate`/`Build`/`Pack`）、`consumers`（是否执行本地消费者矩阵）、`no_sweep`（默认 `true`，跳过数小时 FULL-04 扫描但保留持续 GC、全部具名用例、7 项负向部署与资产溯源校验）、`jobs`（1–8）、`swig_jobs`（1–2）、`use_verified_cache`（默认 `true`，允许 runner 通过 `OCCTWRAP_REUSE_OCCT_RUN` / `OCCTWRAP_REPLAY_AST_RUN` 提供经生产锁与完整哈希校验的 OCCT/AST 复用输入，SWIG/C#/bridge/托管/打包始终重跑）与 `sign_mode`（`none`/`pfx`/`store`/`trusted-signing`，调用 [tools/Sign-Packages.py](../tools/Sign-Packages.py) 输出到 `artifacts/signed/<run_id>/`，不覆写候选也不自动推送）。`WRAPPER_RUN_ID` 使用紧凑格式 `ci-<run_id>-<attempt>`，配合短 runner 工作目录（如 `G:\ar` + `--work w`），确保 Windows MSVC `.obj` 路径不超过 260 字符 `MAX_PATH`。

CI 可以显式选择 Pack 后运行本地消费者矩阵，此时 runner 还须提供 OCCTWRAP_WRONG_ARCHITECTURE_DLL，指向独立构建的 x86/ARM64 DLL；构建说明见 tests/WrongArchitectureProbe。消费者保存实际加载模块路径/哈希，但它仍不等于干净机器。成功和失败报告都保留；候选为可下载 CI artifact。

Linux/macOS 已有独立消费编排源码 tools/Test-ProductionConsumers.py，复用本页的来源检查，并通过 dl_iterate_phdr/dyld 记录实际加载模块。参数与平台边界见 [平台矩阵](platforms.md)。它没有接入自动构建或 CI；Windows 的 workflow 不代表 Unix 已完成 CI。

发布前的独立条件与操作手册见 [许可与版本](release-policy.md)、[多平台分发方案](distribution.md)、[代码签名指南](signing.md)、[平台矩阵](platforms.md)与[发布检查清单](release-checklist.md)。没有公共发布授权时只形成可审阅本地候选。
