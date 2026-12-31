# 平台与兼容矩阵

生产目标采用双基线多目标框架 **`net6.0;netstandard2.0`**（D196，覆盖 `.NET 6 / 7 / 8 / 9 / 10 / 11`、`.NET Standard 2.0 / 2.1` 类库及 64 位 `.NET Framework 4.6.2–4.8.1`，使用冻结的 `.NET SDK 10.0.402` 构建）。首期验收 `win-x64`。以下其他 RID 已有构建入口源码，尚无工具采集、编译或运行结果，不能列为已支持平台。机器可读矩阵见 versions/platforms.json。

| RID | 原生约定 | 源码入口 | 当前生产验证 |
|---|---|---|---|
| win-x64 | MSVC、Release /MD、PE x64、VC++ Runtime | build.ps1 / production.py | **`8.0.1-preview.28`**（2026-12-30–31，D197，MIT + 双基线 `net6.0;netstandard2.0` + 统一 `occt/native/` 子目录部署）：桌面 `p113`（179,602 成员三侧归因，9 包 116.08 MiB）通过全量消费矩阵 `cp113-01`（177,015/179,602）、严格 `REGEN-01`（`p113` vs `r112` 15,579/15,579 零差异）、全框架矩阵 `mtfm113-01`（`.NET 6–11` + 6× `Viewer.Wpf` + `netstandard2.0` 双宿主 + `.NET Framework 4.6.2–4.8.1`）、示例 `s113-01`（5/5）与亮屏自动 UI `ui113-03`（9/9；保留熄屏失败 `ui113-01`/`ui113-02`）；GLES `g87`（179,194 成员三侧归因，9 包 117.96 MiB）通过全量消费矩阵 `c87-02`（176,644/179,194；保留 `c87-01` 失败记录）与 `c87-netfx-01`；干净系统、人工 UI、CI 与签名未运行 |
| linux-x64 | Clang 22.1.3 + LLD、ELF64、Ubuntu 24.04 sysroot（glibc 2.39、libstdc++ 13）、$ORIGIN | production.py + production-linux-x64.json | **`8.0.1-preview.28`**（2026-12-30–31，D197，MIT + 双基线 `net6.0;netstandard2.0` + `occt/native/`）：`lp43`（复用 `lp03` OCCT 与 `lp40` AST，934/934 源码与 `p113` 一致）打包（9 包 276.38 MiB，179,451 成员三侧归因）与不可变候选及跨 RID 比对（`p113` vs `lp43`）已完成；`lc43-01`（WSLg `:0`）通过 `collecting` 165/165 及 164 项功能与 `occt/native/` 零根目录泄漏校验、在 12h 超时线处完成约 89% 扫描，完整重跑 `lc43-02`（`--timeout-seconds 86400`）待补跑（上一完整通过 Linux 全量扫描候选为 `8.0.1-preview.26` `lp41`/`lc41-01` 177,210/179,451）；干净系统、CI、合包与公开发布未运行 |
| linux-arm64 | 原生 ARM64 工具组和 ELF64 | 同上，独立工具锁 | not_run |
| osx-x64 | Xcode/Clang SDK、薄 Mach-O x64、@rpath | 同上，独立工具锁 | not_run |
| osx-arm64 | 原生 ARM64 SDK、薄 Mach-O arm64 | 同上，独立工具锁 | not_run |

Windows ARM64、musl Linux、32 位、移动端和浏览器尚没有生产 profile。只在对应本机架构构建；不使用 Windows Sandbox。macOS minimum deployment target、Linux distribution/glibc baseline 必须由实际机器采集后冻结，模板没有预填一个“已支持”版本。

## 公共类型宽度

NativeLong.i 为 native long/unsigned long 提供固定 C# long/ulong 和 64 位 bridge 参数。Windows 原生 long 仍为 32 位，超范围输入抛 ArgumentOutOfRangeException；不会静默截断。引用参数使用实际 native 类型临时值，返回或异常退出时复制回 ABI 值，不把 64 位 managed ref 强转成 32 位 native ref。size_t/ptrdiff_t 只对应本项目计划的 64 位 RID。

此规则减少 LP64/LLP64 的公共签名差异，不证明所有 API 已跨平台等价。各 RID 还须比较枚举、别名、方法准入、重载选择、条件编译和生成公共 API。不能把某一 RID 的 managed/native 快照与另一 RID 混装。

## 每个 RID 的独立 Gate

1. 官方源码归档、完整编译器/SDK/SWIG library 与 ABI 锁，实际 include 与编译参数一致。
2. 真实 Clang 索引、SWIG 生成、native 与 managed 编译，平台类型宽度和跨程序集互用。
3. 实际包内二进制架构、依赖闭包、SONAME/install name、无开发机路径；Linux 符号最低版本和 macOS deployment target 另外测量。
4. FDD/SCD、Unicode 路径、不同工作目录、缺文件/混装/实际错架构负例和实际加载模块来源。
5. 生命周期、异常、父对象先释放、10,000 次循环、STEP/OCAF/XDE/Mesh 场景，以及适用 sanitizer/泄漏工具。
6. 对应干净系统运行和独立 CI；有 UI 的宿主另验收交互、设备和图形后端。

Windows 使用 Test-ProductionConsumers.ps1；Linux/macOS 的源码入口为 tools/Test-ProductionConsumers.py，共用生产 nupkg 检查和消费资产来源规则。Unix 入口要求成功 Pack 的报告和匹配 host RID，从报告取对应 feed，隔离复制消费者、NuGet cache 与发布输出；已有输出拒绝覆盖。仅给出新的目录名不会开始自动验证，必须显式运行入口。

Unix 仍需在实际目标主机使用以下命令；当前只有 Windows 本机可用，未执行：

```sh
/absolute/python3 tools/Test-ProductionConsumers.py \
  --build-run reports/runs/<successful-pack-id> \
  --run-dir reports/runs/<new-consumer-id> \
  --dotnet /absolute/dotnet \
  --wrong-architecture-binary /absolute/other-architecture-library
```

每种 FDD/SCD 模式使用中文/日文/空格发布目录、不同工作目录、实际 restore/锁/cache/publish/deps 来源检查和完整业务消费者。子进程环境仅保留必要用户/locale/TLS 值，清除 LD/DYLD、OCCT、.NET startup hook 等外部覆盖；使用显式 dotnet、隔离 cache 和 MSBuild 配置。超时终止本次命令的进程组，保存命令、退出码和 stdout/stderr；不停止其他用户进程。

负例保留缺 bridge、混装版本、错误 RID 清单、文件 hash、缺资源和缺依赖清单；实际错架构输入另要求同 OS、另一 64 位架构的真实共享库。没有该输入时保留 incomplete_wrong_architecture_not_run，不能把其他负例通过等同于矩阵通过。构建说明在 tests/WrongArchitectureProbe，驱动不会调用该库。

加载模块来源使用 Windows Process.Modules、Linux glibc dl_iterate_phdr、macOS dyld。消费者完成同步业务场景后读取加载器快照，检查 ABI 调用过的 bridge、包声明的路径/hash、重复 basename 与未声明 OCCT 库；Unix 使用 realpath 解析全部路径分量。macOS 枚举期间图像数变化会重试，持续变化则失败；本采集器不支持应用同时卸载 native 库。独立采集器场景见 tests/LoadedModuleCollection，Windows fixture 已在 checks/20261023-infrastructure-01 通过；Unix 场景未运行。过程与 OS 架构同时写入消费结果；host RID 判断本身不证明没有 Rosetta 或其他模拟层。

以上入口没有执行记录，不证明上述运行 Gate；本机隔离仍不等于干净系统。

## 包合并和宿主

当前每次构建入口产出单 RID 本地 feed，版本组和 ABI 绑定该 RID。不同 RID 的同 id/version nupkg 不能在同一 feed 相互覆盖。独立合包入口 tools/Merge-RidCandidates.py 已编写：先比较源码和托管契约，再形成一个携带多个 RID 原生资产的本地候选。入口尚未执行，当前没有真实合包或任何新增平台通过记录。

合包前的候选比较源码已经写入 tools/Compare-ManagedContracts.py。生产 Build/Pack 以后会调用独立 .NET 10 元数据工具，读取实际程序集的全部类型/成员（含内部 interop）、常量、布局、参数与 MarshalAs、P/Invoke 名称和调用约定；它不加载或执行被检查程序集。本地候选同时携带生成 C#、依赖 props 和编译后 metadata 报告。旧候选缺少这些内容时必须重新构建，不能补写一份推测报告。

候选比较先核对不可覆盖目录的完整 checksum、源码快照、实际 nupkg 和报告中的程序集哈希，再要求相同 Wrapper 版本、作者源码指纹、精确生成 C#/props、类型拥有者、依赖图及 metadata 行。枚举/MarshalAs/重载等差异均保留，不能只比较方法数量。各 RID 的 native ABI 指纹独立保留；MVID/debug 路径和方法 IL 正文不在元数据比较范围，因而还要求源码完全相同，且将来合包后必须重新运行每个 RID 的消费者。

```sh
# 对已经分别成功构建并整理的两个不可覆盖候选执行。
/absolute/python3 tools/Compare-ManagedContracts.py \
  --candidate artifacts/candidates/<windows-candidate> \
  --candidate artifacts/candidates/<linux-candidate> \
  --output reports/managed-contracts/<new-comparison-id>
```

此命令只写兼容性比较报告，不生成合并包、上传或执行 native。2026-12-24（`8.0.1-preview.24` `p105` vs `lp39`）、2026-12-26（`8.0.1-preview.25` `p106` vs `lp40`）、2026-12-27（`8.0.1-preview.26` `p107` vs `lp41`）与 2026-12-30（`8.0.1-preview.28` `p113` vs `lp43`，`reports/preview28-20261230/contract-compare-p113-lp43/summary.json`）均已对真实不可变候选执行 `Compare-ManagedContracts.py`，核验通过且结果明确为 `status=different`（Windows 专属 `OCCT.Wrapper.D3DHost`、`WNT_*`/`Xw_*`、平台导出及 LLP64/LP64 枚举宽度差异，双框架清单零差异），因此维持按 RID 独立候选分发，不执行合包。详细边界见 tools/ManagedContract/README.md。

合包及重新消费入口如下；必须先具备各目标平台独立候选：

```sh
/absolute/python3 tools/Merge-RidCandidates.py \
  --candidate artifacts/candidates/<windows-candidate> \
  --candidate artifacts/candidates/<linux-candidate> \
  --managed-rid win-x64 --output artifacts/candidates/<new-merged-candidate>

/absolute/python3 tools/Test-ProductionConsumers.py \
  --merged-candidate artifacts/candidates/<new-merged-candidate> \
  --run-dir reports/runs/<new-merged-unix-consumer> \
  --dotnet /absolute/dotnet \
  --wrong-architecture-binary /absolute/other-architecture-library
```

Windows 使用 Test-ProductionConsumers.ps1 的 `-MergedCandidate <合包候选目录>` 参数组，代替 `-BuildRun` 和 `-Feed`；仍需 `-RunDir`、`-Python` 与独立错架构 DLL。Unix 自动选择实际 host RID，Windows 首期限定 win-x64。

合包要求至少两个不同 RID 的不可覆盖候选，输出不得位于任何输入候选内。默认优先选 win-x64 的托管程序集，也可显式指定输入中的另一个 RID。所有输入必须具有一致的源码、生成 C#/props、托管元数据和类型/模块图；资源、许可与说明文件也必须逐字节一致。签名输入拒绝重写。各 RID 原生资产仍保留标准 runtimes/<rid>/native 路径，托管 DLL 取所选来源，并更新全部变体中的托管文件哈希。

每个模块仍只有一个 contentFiles 下的清单。schema 2 用 variants 保存各 RID 原有 schema 1 清单和独立 ABI；OcctRuntime 根据进程平台选择，拒绝缺失 RID、重复 RID、嵌套 schema 或重定向到另一 RID。包 targets 要求消费者显式设置已打包的 RuntimeIdentifier，资源布局保持共享。没有新增 DLL resolver。

合包保存输入证据、共同源码/生成输入、每 RID 包检查、checksum 与 multi-rid-candidate.json。再次消费时复核实际合包和托管来源；缓存检查全部 RID 的 native 文件，portable restore 检查全部 runtimeTargets，RID restore/publish/deps 只接受所选 RID。部署负例只修改所选变体并保留外层清单。

所有合包 runtime/consumer/clean-machine/CI 状态重新记为 not_run，不能沿用原单 RID 结果。test_multi_rid.py、test_consumer_assets.py、test_unix_consumers.py 与 tests/DeploymentManifest 为相关场景源码；Python 规则场景已在 20261023-member-version-local-01 执行，DeploymentManifest .NET 场景已在 checks/20261023-infrastructure-01 通过；合成 ZIP/metadata fixture 不能证明真实 NuGet、SWIG 或 native 行为。

WPF 查看器为独立 `net*-windows` 宿主（已在 `8.0.1-preview.28` `mtfm113-01` 验证 `net6.0-windows` 至 `net11.0-windows` 全部 6 版构建与资产溯源，并通过 `ui113-03` 9/9 自动 UI），产品模块保持平台中立的 `net6.0;netstandard2.0` 双基线与统一 `occt/native/` 原生子目录部署。CLI 建模、XDE、OBJ 示例可作为未来平台消费者源码；有源码不等于已验证。NativeAOT、trimmed、single-file 和同进程多 OCCT 版本仍分别未承诺。
