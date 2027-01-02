# 公开发布与外部验收操作手册（Release Checklist）

本清单用于完成无法由开发机自动替代的外部/所有者发布门禁。每项完成后请将真实日志、机器信息与产物哈希归档至 `reports/release-<version>/`，再更新 [progress.md](progress.md) 与 [project-state.json](project-state.json)。

## 发布前置状态核对

在执行以下外部步骤前，确认目标预览版本（当前已公开 MIT 候选 **`8.0.1-preview.28`**，D197，证据归档 `reports/preview28-20261230/`；最新三平台全量本机通过的按 profile 包 ID 候选 **`8.0.1-preview.29`**，D198，证据归档 `reports/preview29-20270102/`）已满足：

- [x]（`preview.25`–`preview.29` 均已核验）根目录 [LICENSE](../LICENSE) 与 [packages/licenses/LICENSE_MIT.txt](../packages/licenses/LICENSE_MIT.txt) 逐字节一致（MIT License）。
- [x]（`preview.25`–`preview.29` 均已核验）[THIRD-PARTY-NOTICES.md](../packages/licenses/THIRD-PARTY-NOTICES.md) 与当前冻结锁中的 OCCT 8.0.1、`native/occt-patches/interface-paramset.json` 及全部第三方依赖版本/哈希一致。
- [x]（`preview.28` 三平台 `p113`/`g87`/`lp43` 与 `cp113-01`/`mtfm113-01`/`s113-01`/`ui113-03`/`c87-02`/`c87-netfx-01`/`lc43-03` 全部通过；`preview.29` 三套包 ID `p114` `OCCT.Wrapper.*` / `g89` `OCCT.Wrapper.GLES.*` / `lp44` `OCCT.Wrapper.Linux.*` 与 `cp114-01`/`mtfm114-01`/`s114-01`/`ui114-02`/`c89-02`/`c89-netfx-01`/`lc44-01` 全部通过）全部 27 个 `.nupkg` 核验含双目标框架 `lib/net6.0/` + `lib/netstandard2.0/`、`native/<rid>/`（零 `runtimes/`）、MIT 许可与 `icon.png`。
- [x]（`preview.28` `p113` vs `r112` 与 `preview.29` `p114` vs `r114` 均通过 15,579/15,579 零差异）严格 `REGEN-01`（`tools/delivery.py compare-generation`）返回 `status: "passed"`（0 差异，含 `modules.cmake`）。

---

## 门禁 1：独立干净机器验证（`CONSUME-02`，禁止使用 Windows Sandbox）

目标：在**未安装 OCCT SDK、未配置 OCCT/开发机 PATH、未安装 Visual Studio 构建工具**的独立干净 Windows x64（与独立干净 Ubuntu 24.04 x64）机器上，仅从目标候选的本地 `.nupkg` 源消费并运行。

### 1.1 Windows x64 干净机步骤

1. **前置条件**：干净 Windows x64 仅安装 `.NET 10` SDK（用于构建测试消费者）或仅运行已发布的自包含目录 + **Microsoft Visual C++ 2015–2022 x64 Redistributable**（记录具体安装版本号）。
2. **仅复制发布输入**：将目标候选目录的 `feed/`（9 个 `.nupkg` + `SHA256SUMS`）、仓库 `samples/`、`tests/Production.Consumer/` 与 `tools/`（或仅复制自包含发布测试产物与校验和）拷贝到干净机。核对 `SHA256SUMS`。
3. **验证环境干净**：确认系统/用户 `PATH` 及 `CSF_*`、`CASROOT`、`OCCT*` 环境变量均为空或不含任何开发机路径，记录 `Get-ChildItem Env:` 摘要与 OS/CPU/VC++ Runtime 版本。
4. **消费与运行（设置 `DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=0`）**：
   - 使用仅指向本地 `feed/` 的 `NuGet.Config`（`<clear />` + 本地源映射 `OCCT.Wrapper.*`）执行 `dotnet restore`、`dotnet publish -c Release -r win-x64 --self-contained false` 与 `--self-contained true`（测试含中文/日文/空格路径及异工作目录）。
   - 运行 4 个控制台示例（`ModelingStep`、`XdeAssembly`、`MeshExport`、`EssentialsSuite`）及 `Production.Consumer` 命名场景 + 负面场景，确认加载模块全部来自发布目录（`Process.Modules` 校验）。
5. **留存证据**：保存命令、退出码、输出日志、已加载模块清单、OS/VC++ 版本，并将 `clean_machine` 记为 `passed`（附机器说明）。

### 1.2 Linux x64 干净机步骤

1. **目标环境**：全新 Ubuntu 24.04 LTS x86_64（`glibc >= 2.39`，无 `/opt/occtwrap` 与开发机工具链）；如需渲染/窗口测试安装常规 X11/OpenGL 运行库（`libx11-6`、`libgl1` 等并记录精确包版本）。
2. **复制 `feed/`**（9 个 `linux-x64` `.nupkg` + `SHA256SUMS`）并核对哈希。
3. **执行消费与运行**：使用 `tools/Test-ProductionConsumers.py` 或独立 `dotnet publish -c Release -r linux-x64`（FDD 与 SCD），确认 `dl_iterate_phdr` 仅加载包内部署至 `occt/native/` 的共享库与系统库，应用根目录零原生 `.so` 泄漏且无 `$ORIGIN` 之外的开发机路径。

---

## 门禁 2：人工 UI 验收（`Viewer.Wpf`）

**状态：已完成所有者人工验收（2026-12-31，对象 `8.0.1-preview.28`）。** 自动化脚本 `ui113-03` / `ui107-03` / `ui106-01` / `ui105-01`（9/9；`preview.28` 熄屏白屏失败记录 `ui113-01`/`ui113-02` 已保留）覆盖脚本可观测项；2026-12-31 仓库所有者已明确确认完成 `Viewer.Wpf` 人工 UI 验收（后续若改写 `Viewer.Wpf` 或渲染契约再按以下清单复验）：

1. [x] 从目标版本的本地 `feed/` 发布 `samples/Viewer.Wpf`（`dotnet publish -c Release -r win-x64`），记录发布目录路径与 `SHA256SUMS`。
2. [x] 启动 `Viewer.Wpf.exe`，确认主窗口正常显示、无异常弹窗。
3. [x] 加载内置 Box 模型：确认 3D 网格清晰渲染、光照/法向正常。
4. [x] 打开含中文/空格路径的 `.step` 文件（如 `ModelingStep` 输出的 STEP）：确认后台加载不卡死 UI，加载后正确显示几何体。
5. [x] 交互操作：左键拖动旋转、滚轮缩放、点击适合窗口（Fit），确认流畅无闪烁或崩溃。
6. [x] 取消与错误恢复：尝试加载大文件时取消或加载损坏/非 STEP 文件，确认提示错误且保留先前已加载模型，不崩溃。
7. [x] 正常关闭窗口：确认进程完全退出（任务管理器无残留进程）、无崩溃转储。

---

## 门禁 3：手动触发 CI（`.github/workflows/production-candidate.yml`）

1. **Runner 准备**：配置带标签 `[self-hosted, Windows, X64, occt-wrapper]` 的专用 Windows x64 runner（推荐使用短安装目录如 `G:\ar` 及 `--work w` 以满足 Windows MSVC 260 字符 `MAX_PATH` 预算），确保工具版本与 `versions/production/win-x64.lock.json` 完全一致，并在 runner 子进程内（不写入持久 PATH）提供 `pwsh` 7.4+。
2. **环境变量**：在 runner 进程环境设置：
   - `OCCTWRAP_PYTHON`：锁定 Python 3.12 绝对路径
   - `OCCTWRAP_TOOL_DESCRIPTOR`：本机工具描述文件绝对路径
   - `OCCTWRAP_WRONG_ARCHITECTURE_DLL`：独立编译的 x86/ARM64 DLL 路径（用于负面场景）
   - （可选）`OCCTWRAP_REUSE_OCCT_RUN` / `OCCTWRAP_REPLAY_AST_RUN`：经生产锁与完整 SHA-256 校验的已验证输入（SWIG/C#/原生桥接/托管编译/打包仍全量执行）
   - （当启用复用或第三方锁引用历史迁移锁时）`OCCTWRAP_LOCK_HISTORY_DIR`：指向本机保存的只读 `versions/production/history` 目录（该目录被 `.gitignore` 排除，不纳入 Git 仓库，运行时仍按精确 SHA-256 校验）
3. **触发**：在 GitHub Actions 中手动触发 `Production candidate (manual only)`（`workflow_dispatch`），按需选择 `action=Pack`、`consumers=true`、`no_sweep=true|false`、`jobs=8`、`swig_jobs=2` 与 `sign_mode`。
4. **归档核验**：下载 CI 上传的 `production-ci-*` artifact，核对 `package-inspection.json`、`candidate.json`（`wrapper_license: "MIT"`）及消费者矩阵结果，登记 run URL 与摘要至 `docs/progress.md`。

---

## 门禁 4：LGPL 2.1 + OCCT Exception 对应源码与合规交付

公开发布二进制 NuGet 包时，必须在同一发布渠道（如 GitHub Release）随附完整对应源码（Complete Corresponding Source）。`v8.0.1-preview.25` 已在 GitHub Prerelease 附带上游 `occt-8.0.1.tar.gz` 与 `win-x64` 桌面 `SHA256SUMS`；后续版本（如 `8.0.1-preview.26`）及 GLES/Linux 发布按相同要求执行：

1. **上游 OCCT 8.0.1 原始源码归档**：
   - `OCCT-b8f597c677811d1f9f4d8a97f5ae2825c0353a42.tar.gz`
   - 核对 SHA-256 = `DBA62B81078DD43CEC23FEBA89432BE301582341001EDAD1B93342AD8BDA35EA`。
2. **本仓库对应源码与补丁快照**（可直接取自不可变候选的 `source/` 目录打包为 `OCCT.CSharp.Wrapper-<version>-source.tar.gz`）：
   - 必须包含根目录 `LICENSE`（MIT）、`packages/licenses/*`（`LICENSE_MIT.txt`、`LICENSE_LGPL_21.txt`、`OCCT_LGPL_EXCEPTION.txt`、`THIRD-PARTY-NOTICES.md`）、`native/occt-patches/interface-paramset.json`、`CMakeLists.txt`、`generator/`、`tools/` 与 `versions/production/*.lock.json`。
3. **第三方原生库源码坐标**：确认 [THIRD-PARTY-NOTICES.md](../packages/licenses/THIRD-PARTY-NOTICES.md) 中列出的 FreeType 2.13.3、Tcl/Tk 8.6.16、VTK 9.3.0-paraview-5.12.0、RapidJSON 1.1.0、zlib 1.3.1、ANGLE chromium_7258 归档及哈希可追溯，且包内 `licenses/<dep>/` 已随包携带。

---

## 门禁 5：多 RID 分发策略、包签名与正式推送

### 5.1 多 RID 双轨分发策略（详见 [docs/distribution.md](distribution.md)）

`Compare-ManagedContracts.py` 已证实 `win-x64`（桌面）、`win-x64`（GLES）与 `linux-x64` 托管契约存在真实平台差异（`D3DHost`、`WNT_*`/`Xw_*` 及 MSVC/Clang 无作用域枚举底层宽度不同），**不合并为单一多 RID 包**。公开分发采用双轨方案（D198）：
- **`8.0.1-preview.28`（已发布）**：NuGet.org 托管 `win-x64` 桌面版 9 包（`OCCT.Wrapper.*`）；GitHub Prerelease [`v8.0.1-preview.28`](https://github.com/yoi102/OCCT.CSharp.Wrapper/releases/tag/v8.0.1-preview.28) 附带三平台独立离线 feed 归档、逐包 `SHA256SUMS.txt` 与完整 LGPL 2.1 对应源码。
- **`8.0.1-preview.29+`**：通过 `package_id_prefix` 区分三个 profile 的 NuGet 包 ID——桌面 `OCCT.Wrapper.*`、GLES `OCCT.Wrapper.GLES.*`、Linux `OCCT.Wrapper.Linux.*`（程序集与 `OCCT` 命名空间保持完全一致），三套包均可免鉴权直推 NuGet.org 且零冲突。

### 5.2 包签名与校验（详见 [docs/signing.md](signing.md)）

使用非原地改写的统一签名与校验入口 [tools/Sign-Packages.py](../tools/Sign-Packages.py)（支持 `--mode pfx` / `--mode store` / `--mode trusted-signing`，自动执行 `dotnet nuget verify --all -v detailed`、重新核验 `delivery.inspect_feed`、生成 `SHA256SUMS` 与 `signing-report.json`，且绝不将密码写入日志或污染持久 `PATH`）。向 NuGet.org 发布作者签名包必须使用链接至 Windows 公开根 CA 的证书并加 RFC 3161 时间戳（自签名证书仅用于加 `--allow-untrusted-root` 的本地演练，报告强制记 `nuget_org_eligible: false`）。

### 5.3 推送（仅在以上门禁全部完成且经所有者最终确认后执行）

1. 先推送至私有/预发 NuGet feed 或 GitHub Packages 进行一次真实 `dotnet restore` 演练。
2. 确认无误后推送至目标公共 NuGet 源（`dotnet nuget push "*.nupkg" --api-key <KEY> --source https://api.nuget.org/v3/index.json`），同时发布带完整对应源码与 `SHA256SUMS` 的 GitHub Release。
3. 将签名校验日志、发布 URL 与时间戳记录至 `docs/progress.md` 与 `docs/project-state.json`；发现坏包时绝不覆写旧版本，仅递增版本号重新发布。
