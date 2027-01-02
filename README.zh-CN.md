<p align="center">
  <img src="packages/icon.png" alt="OCCT.CSharp.Wrapper" width="96" height="96" />
</p>

# OCCT.CSharp.Wrapper

[English](README.md) | **简体中文** | [日本語](README.ja.md)

面向 **`.NET 6 / 7 / 8 / 9 / 10 / 11`**、**`.NET Standard 2.0 / 2.1`** 与 **64 位 `.NET Framework 4.6.2–4.8.1`**（双基线多目标 `net6.0;netstandard2.0`）的 **Open CASCADE Technology（OCCT 8.0.1）** 模块化 SWIG C# 封装库。

`OCCT.CSharp.Wrapper` 提供完整的自动化绑定流水线——从 OCCT CMake 元数据与 Clang AST 索引出发，经由 SWIG C# 后端生成托管代理与纯 C++ 原生桥接层（不使用 C++/CLI），最终按功能边界打包为模块化 NuGet 包，覆盖桌面 OpenGL 与 OpenGL ES 两种后端下的全部 75 个上游 OCCT 目标。

> **当前状态**：最新公开发布的 MIT 预览版为 **`8.0.1-preview.29`**（D198，双基线 `net6.0;netstandard2.0` + 统一 **`occt/native/`** 原生子目录部署，消费端 exe 根目录零原生库泄漏 + 按 profile 区分 NuGet 包 ID）：三套共 **27 / 27** 个包（`OCCT.Wrapper.*`、`OCCT.Wrapper.GLES.*`、`OCCT.Wrapper.Linux.*`）已提交至 [NuGet.org](https://www.nuget.org/)（当前未签名；详见 [docs/distribution.md](docs/distribution.md)），[GitHub Prerelease `v8.0.1-preview.29`](https://github.com/yoi102/OCCT.CSharp.Wrapper/releases/tag/v8.0.1-preview.29) 附带三平台独立离线 feed 归档与完整 LGPL 2.1 对应源码。`8.0.1-preview.28` 与 `8.0.1-preview.29` 均已通过 100% 三平台全量本机验证（含严格 `REGEN-01` 15,579/15,579 零差异、`.NET 6–11` / `netstandard2.0` / `.NET Framework 4.6.2–4.8.1` 全框架矩阵、自动 + 所有者人工 `Viewer.Wpf` UI 验收、手动自托管 CI [Run `52941140174`](https://github.com/yoi102/OCCT.CSharp.Wrapper/actions/runs/52941140174) 与本地自签名演练 `sign-smoke-20261231-02`）。仅余外部硬件/证书门禁：独立干净系统 `CONSUME-02` 与面向 `8.0.1-preview.30+` 的公网受信任 CA 正式代码签名（见 [docs/signing.md](docs/signing.md)、[docs/release-checklist.md](docs/release-checklist.md)）。

---

## 核心特性

- **OCCT 8.0.1 全量覆盖**：联合读取 OCCT `adm/MODULES` 与 `PACKAGES.cmake` 元数据并经 Clang AST 索引；桌面与 GLES 配置并集覆盖全部 **75** 个上游目标、**25** 个模块（`win-x64` 桌面版生成、原生编译与托管编译均达 **179,602** 个成员，`pending: 0`）。
- **纯 C++ Bridge + 多框架 P/Invoke + 整洁 `occt/native/` 子目录**：基于 **SWIG 4.5.1** 与标准 C++17 原生桥接库（`OCCT.Wrapper.<Module>.Native`），无 C++/CLI（`/clr`）依赖。通过 `net6.0;netstandard2.0` 双基线同时覆盖 `.NET 6–11+`（零外部 NuGet 依赖）、`.NET Standard 2.0 / 2.1` 类库与 64 位 `.NET Framework 4.6.2–4.8.1`（仅 `OCCT.Wrapper.Modeling` 在 `netstandard2.0` 引入 `System.Memory 4.5.5`）。全部原生桥接、OCCT Toolkit、第三方原生库与 `DRAWEXE` 统一收纳部署至 **`occt/native/`**（与 `occt/manifests/`、`occt/<resources>/` 同处 `occt/` 下），保持消费应用 `exe` 根目录零原生库杂乱文件。
- **确定性所有权与内存安全**：
  - `Handle_<T>` 代理管理 OCCT 入侵式 Handle，不直接 delete 底层 `Standard_Transient`。
  - 值返回自动安全复制；可变引用、借用视图、保活依赖与 C# 委托求值回调均有明确生命周期契约。
  - 所有 P/Invoke 原生入口均转译异常；`Dispose()` 幂等，并在进入原生指针前拦截释放后调用。
- **模块化 NuGet 分发**：25 个模块程序集及对应 bridge 按产品边界组合为 **7** 个产品 NuGet 包与 **2** 个依赖型元包（`Essentials` 与 `All`），所有公开类型统一位于 `OCCT` 命名空间。
- **可移植、可配置的本地工作目录**：隔离构建副本、缓存与大体积中间产物默认位于当前仓库内的 `.work/` 目录，可通过命令行参数、环境变量或 git 忽略的本地配置文件自由切换路径。

---

## 技术基线

| 项目 | 基线 |
|---|---|
| Wrapper 版本 | `8.0.1-preview.29`（前三段跟随冻结 OCCT，后缀 `-preview.N`） |
| 上游 OCCT | `8.0.1`（`V8.0.1`，commit `b8f597c677811d1f9f4d8a97f5ae2825c0353a42`） |
| 绑定生成器 | `SWIG 4.5.1`（`v4.5.1`，commit `88649f559942c29a228fa783dd01581e217bcb20`）+ Clang AST |
| 目标框架 | 双基线 **`net6.0;netstandard2.0`** — 支持 `.NET 6 / 7 / 8 / 9 / 10 / 11`、`.NET Standard 2.0 / 2.1` 与 64 位 `.NET Framework 4.6.2–4.8.1`（WPF 示例已验证 `net6.0-windows`–`net11.0-windows`） |
| C++ 标准 | `C++17`（Release，Windows 使用动态 CRT） |
| 已完成本机验证的 RID | `win-x64`（桌面 OpenGL 与 GLES）、`linux-x64`（Ubuntu 24.04 / glibc 2.39 基线） |
| 规划中 RID（尚未验证） | `linux-arm64`、`osx-x64`、`osx-arm64` |
| 包装层许可证 | **MIT**（[LICENSE](LICENSE)）；随包 OCCT 为 **GNU LGPL 2.1 + OCCT Exception** |

---

## NuGet 包结构

模块仍是 SWIG 生成、类型唯一归属、托管程序集与原生 bridge 的单位；NuGet 包按产品功能分组发布，每个原生动态库与资源文件保持唯一归属，绝不重复打包。

| NuGet 包 | 包含的模块 | 适用场景 |
|---|---|---|
| `OCCT.Wrapper.Modeling` | `Foundation`、`Geometry`、`Topology`、`Modeling`、`Mesh` | 基础数学、曲线曲面、B-Rep 建模、布尔运算、网格剖分 |
| `OCCT.Wrapper.Visualization` | `Visualization`、`MeshVS` | AIS、V3d、Graphic3d、网格可视化 |
| `OCCT.Wrapper.Rendering` | `Rendering`、`D3DHost` *（win-x64 桌面）* / `Rendering` *（GLES 与 linux-x64）* | OpenGL / GLES 渲染后端 |
| `OCCT.Wrapper.OCAF` | `OCAF`、`TObj` | 文档框架、标签、属性、事务与持久化 |
| `OCCT.Wrapper.DataExchange` | `DataExchange`、`STEP`、`XDE`、`IGES`、`STL`、`VRML`、`OBJ`、`PLY`、`GLTF`、`MeshExchange`、`Cascade`、`Express` | CAD/网格格式读写、XDE 装配 |
| `OCCT.Wrapper.IVtk` | `IVtk` | VTK 9.3 可视化集成 |
| `OCCT.Wrapper.Draw` | `Draw` | OCCT Draw 测试台（`DRAWEXE`） |
| `OCCT.Wrapper.Essentials` *（元包）* | 依赖 `Modeling`、`Visualization`、`Rendering`、`OCAF`、`DataExchange` | 常规 CAD 应用推荐默认入口（不含 VTK 与 Draw） |
| `OCCT.Wrapper.All` *（元包）* | 依赖 `Essentials`、`IVtk`、`Draw` | 完整 OCCT 全模块集合 |

> **按 RID 独立分发**：跨 RID 托管契约比对（`p113` vs `lp43`）已确认各平台存在真实 API 与枚举底层宽度差异（如 `D3DHost`、`WNT_*`/`Xw_*`、MSVC 与 Clang 无作用域枚举宽度不同）。因此 `win-x64` 桌面、`win-x64` GLES 与 `linux-x64` 保持各自独立的单 RID feed——同一应用请统一使用完全一致的版本与 RID/后端配置。详见 [packages/README.md](packages/README.md) 与 [docs/release-policy.md](docs/release-policy.md)。

---

## 快速开始

### 1. 引用 NuGet 包

从 [NuGet.org](https://www.nuget.org/)（`win-x64` 桌面预览版）或本地候选 feed 引用精确版本，并显式指定目标 RID：

```xml
<!-- 现代 .NET（net6.0 / net7.0 / net8.0 / net9.0 / net10.0 / net11.0） -->
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <RuntimeIdentifier>win-x64</RuntimeIdentifier>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="OCCT.Wrapper.Essentials" Version="[8.0.1-preview.28]" />
  </ItemGroup>
</Project>
```

对于 **64 位 `.NET Framework 4.6.2–4.8.1`**（SDK 风格 `PackageReference`），设置 `<PlatformTarget>x64</PlatformTarget>` 与 `<Prefer32Bit>false</Prefer32Bit>` 即可——包内 `buildTransitive/` 目标会在所有受支持的 `.NET` 与 `.NET Framework` 宿主中自动将原生库与资源部署至 `occt/native/` 与 `occt/`，并在编译期拦截 `PlatformTarget=x86` 或不匹配的 `RuntimeIdentifier`。通用类库可直接面向 `netstandard2.0`。

或使用 .NET CLI 安装：

```powershell
dotnet add package OCCT.Wrapper.Essentials --version 8.0.1-preview.28
```

### 2. 最小 C# 示例（创建盒体并导出 STEP）

```csharp
using OCCT;

OcctRuntime.Initialize();

using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
using var shape = builder.Shape();
if (!builder.IsDone())
    throw new InvalidOperationException("Box construction failed.");

using var props = new GProp_GProps();
BRepGProp.VolumeProperties(shape, props, true, false, false);
Console.WriteLine($"Volume: {props.Mass():R}");

using var writer = new STEPControl_Writer();
if (writer.Transfer(shape, STEPControl_StepModelType.STEPControl_AsIs) != IFSelect_ReturnStatus.IFSelect_RetDone)
    throw new InvalidOperationException("STEP transfer failed.");
if (writer.Write("box.step") != IFSelect_ReturnStatus.IFSelect_RetDone)
    throw new IOException("STEP write failed.");
```

### 运行时注意事项

- 调用任何 OCCT 原生 API 前须先调用 `OcctRuntime.Initialize()`；部署时保留统一的 `occt/` 目录（含 `occt/native/`、`occt/manifests/` 与 `occt/<resources>/`），应用程序 `exe` 根目录不会散落原生 DLL/SO。
- 所有拥有原生对象的代理都应及时 `Dispose()`（推荐使用 `using`）。不支持对同一代理实例并发调用方法与 `Dispose()`。
- **Windows 前置条件**：即使采用自包含（self-contained）`.NET` 发布，目标机器仍须安装 **Microsoft Visual C++ x64 Runtime**。
- **Linux 前置条件**：`linux-x64` 包基于 Ubuntu 24.04（`glibc 2.39` / `libstdc++`）构建。

---

## 示例工程

独立示例解决方案 [OCCT.CSharp.Wrapper.Samples.slnx](OCCT.CSharp.Wrapper.Samples.slnx) 直接通过 `PackageReference` 消费生成的 `.nupkg` 包（不引用源码工程，也不手抄私有 DLL）：

| 示例 | 目标 | 内容 |
|---|---|---|
| [samples/ModelingStep](samples/ModelingStep) | `net10.0` / `win-x64` | 创建 10×20×30 盒体、校验有效性并计算体积、导出 STEP |
| [samples/XdeAssembly](samples/XdeAssembly) | `net10.0` / `win-x64` | 多实例 XDE 装配（名称、颜色、位置）并导出 STEPCAF |
| [samples/MeshExport](samples/MeshExport) | `net10.0`（默认 `win-x64`） | 对盒体或导入的 STEP 进行网格剖分并导出 OBJ |
| [samples/EssentialsSuite](samples/EssentialsSuite) | `net10.0` / `win-x64` | 仅引用 `OCCT.Wrapper.Essentials`，验证 23 个模块加载、STEP 往返、网格与 OpenGL 上下文 |
| [samples/Viewer.Wpf](samples/Viewer.Wpf) | `net10.0-windows` / `win-x64` | WPF `Viewport3D` 查看器，支持后台加载 STEP、旋转、缩放与适合窗口 |

还原、发布、运行命令及查看器生命周期说明见 [samples/README.md](samples/README.md)。

---

## 从源码构建

### 可配置的本地工作副本 / 缓存目录

隔离构建副本、缓存和大体积中间产物**默认位于当前仓库根目录下的 `.work/`**（配置于 [generator/config/workspace.json](generator/config/workspace.json)，已加入 `.gitignore` 且不计入 `source_inventory`），不再写死任何盘符路径。

可按以下优先级（从高到低）随时配置到其他目录（例如换到更大空间的磁盘或更短的路径）：

1. **命令行参数**：向 `tools/New-LocalWorkspace.py` 传入 `--cache-root <路径>`（或显式 `--output <路径>`）
2. **环境变量**：设置 `OCCTWRAP_CACHE_ROOT`
3. **本机覆盖配置文件（git 忽略，不影响源码指纹）**：创建 `artifacts/local-workspace.json`（或通过 `OCCTWRAP_WORKSPACE_CONFIG` 指定自定义 JSON 文件）：
   ```json
   {
     "cache_root": "D:/work/occt-wrapper"
   }
   ```
4. **仓库默认配置**：[generator/config/workspace.json](generator/config/workspace.json)（`"cache_root": ".work"`，相对仓库根目录解析）

> **Windows 路径长度提示**：全量 OCCT + SWIG 生成路径较深。若 Windows 未启用长路径支持（`LongPathsEnabled`），建议使用较短的 `--run-id`（如 `w01`），或通过 `OCCTWRAP_CACHE_ROOT` / `artifacts/local-workspace.json` 指定较短目录。

### 构建环境要求

- **Windows（`win-x64`）**：PowerShell 7.4+、`.NET SDK 10.0.402`、MSVC v143（`14.44`）、Windows SDK `10.0.26100.0`、CMake `4.4.2`、Ninja `1.13.2`、Clang、Python 3.12、SWIG 4.5.1。冻结工具链见 [versions/production/win-x64.lock.json](versions/production/win-x64.lock.json)。
- **Linux（`linux-x64`）**：POSIX `sh`、`.NET SDK 10.0.402`、Clang + LLD、Ubuntu 24.04 sysroot、CMake、Ninja、Python 3.12、SWIG 4.5.1。冻结工具链见 [versions/production/linux-x64.lock.json](versions/production/linux-x64.lock.json)。
- 每台构建机需提供显式工具描述 JSON（模板见 `versions/tool-descriptor.*.example.json`），并通过 `tools/delivery.py capture-tools` 核验与冻结工具链锁一致；脚本不会自动浮动获取工具版本。

### 生产构建命令

**Windows（PowerShell 7.4+）：**

```powershell
# 1. 创建隔离工作副本（默认位于 <仓库目录>/.work/<run-id>/workspace）
& <Python路径> ./tools/New-LocalWorkspace.py --run-id <run-id>

# 可选：通过环境变量或命令行参数指定自定义缓存目录
# $env:OCCTWRAP_CACHE_ROOT = 'D:/work/occt-wrapper'
# & <Python路径> ./tools/New-LocalWorkspace.py --cache-root D:/work/occt-wrapper --run-id <run-id>

# 2. 进入副本工作目录并执行生产打包（桌面 OpenGL）
Set-Location ./.work/<run-id>/workspace
pwsh -NoProfile -File ./build.ps1 `
  -Profile Production -Action Pack -Modules All `
  -Python <Python路径> `
  -ToolDescriptor <本机描述文件.json> `
  -ToolchainLock versions/production/win-x64.lock.json `
  -RunId <run-id>

# 如构建 Windows GLES 后端，追加参数：
# -ProductionConfig generator/config/production-gles.json
```

**Linux（`linux-x64`）：**

```sh
python3 ./tools/New-LocalWorkspace.py --run-id <run-id>
cd ./.work/<run-id>/workspace
OCCTWRAP_PYTHON=/absolute/path/to/python3 sh ./build.sh \
  --config generator/config/production-linux-x64.json \
  --descriptor /absolute/path/to/linux-tool-descriptor.json \
  --tool-lock versions/production/linux-x64.lock.json \
  --run-id <run-id> --action Pack
```

- `build.ps1` / `build.sh` 会依次校验冻结输入、编译安装 OCCT、运行 Clang AST 索引与 SWIG、编译原生与托管双侧、扫描二进制/包内容，并将 9 个 `.nupkg` 输出到 `artifacts/production/<rid>/<run-id>/feed/`，运行日志位于 `reports/runs/<run-id>/`。
- 包消费矩阵（`tools/Test-ProductionConsumers.ps1` / `tools/Test-ProductionConsumers.py`）、示例验证（`tools/Test-ProductionSamples.py`）与不可变候选整理（`tools/delivery.py candidate`）均为独立显式入口，详见 [docs/delivery.md](docs/delivery.md) 与 [docs/generator.md](docs/generator.md)。
- 禁止手工编辑 `generated/`，所有修复应在生成器规则、`.i` 接口、typemap 或原生 adapter 中完成并重新生成。
- 生产主解决方案为 [OCCT.CSharp.Wrapper.sln](OCCT.CSharp.Wrapper.sln)（27 个项目）；历史 P0/P1 最小链路保留在 [OCCT.CSharp.Wrapper.Bootstrap.sln](OCCT.CSharp.Wrapper.Bootstrap.sln)（`-Profile Bootstrap`）。

### 生成器单元测试

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = '0'
& <Python路径> -m unittest discover -s tests/Generator.Tests -p "test_*.py"
```

---

## 验证状态与发布边界

项目严格区分生成、编译、本机包消费、干净系统、UI、CI 与公开发布各层状态，互不替代。

### 最新本机验证并公开发布候选：`8.0.1-preview.29`（D198，MIT，`net6.0;netstandard2.0` + `occt/native/` + 按 profile 包 ID）

| 平台 / 配置（NuGet 包前缀） | 构建 / 消费矩阵 | 生成与双侧编译成员 | 已验证目标框架与专项检查 |
|---|---|---|---|
| `win-x64` 桌面（`OCCT.Wrapper.*`） | `p114` / `cp114-01` + `mtfm114-01` + `s114-01` + `ui114-02` | 179,602（`pending: 0`；原生、`net6.0`、`netstandard2.0` 三侧全量归因） | 全量扫描 `cp114-01` **177,015 / 179,602**（10/10，根目录 0 原生 DLL）；严格 `REGEN-01` `p114` vs `r114` **15,579 / 15,579** 零差异；`.NET 6.0–11.0`（6/6 + 6 版 `Viewer.Wpf`）；`.NET Standard 2.0` 双宿主；`.NET Framework 4.6.2–4.8.1`；示例 `s114-01` 5/5；自动 UI `ui114-02` **9/9** + 所有者人工 UI 验收 |
| `win-x64` GLES（`OCCT.Wrapper.GLES.*`） | `g89` / `c89-02` + `c89-netfx-01` | 179,194（`pending: 0`；原生、`net6.0`、`netstandard2.0`） | 全量扫描 `c89-02` **176,644 / 179,194**（10/10，根目录 0 原生 DLL）；`c89-netfx-01`（`netstandard2.0` + `.NET Framework 4.6.2–4.8.1`）全通过 |
| `linux-x64`（`OCCT.Wrapper.Linux.*`，WSL Ubuntu 24.04） | `lp44` / `lc44-01` | 179,451（`pending: 0`；原生、`net6.0`、`netstandard2.0`） | 全量扫描 `lc44-01`（WSLg `:0`）**177,164 / 179,451**（10/10，7/7 负例含真实 ARM64 ELF，根目录 0 `.so`）；跨 RID 比对（`p114` vs `lp44`，0 项 `framework` 差异）。前序 `8.0.1-preview.28` 亦已完成 `lc43-03`（**177,160 / 179,451**，10/10） |

### 已完成与待执行的外部 / 所有者门禁

完整操作步骤见 [docs/release-checklist.md](docs/release-checklist.md)、[docs/distribution.md](docs/distribution.md) 与 [docs/signing.md](docs/signing.md)：

- **已完成（D198）**：
  - 手动触发自托管 CI（[Run `52941140174`](https://github.com/yoi102/OCCT.CSharp.Wrapper/actions/runs/52941140174)，`8.0.1-preview.29` `ci-52941140174-1`：9 包打包、179,602 成员×3、快速消费者矩阵 168/168×3 + 7/7 负例、artifact 上传通过）
  - 三平台公开分发：`8.0.1-preview.29` 全部 27 包（`OCCT.Wrapper.*`、`OCCT.Wrapper.GLES.*`、`OCCT.Wrapper.Linux.*`）已提交至 [NuGet.org](https://www.nuget.org/)，[GitHub Prerelease `v8.0.1-preview.29`](https://github.com/yoi102/OCCT.CSharp.Wrapper/releases/tag/v8.0.1-preview.29)（及 `v8.0.1-preview.28`）附离线 feed 归档与 LGPL 2.1 对应源码
  - 所有者 `samples/Viewer.Wpf` 人工 UI 验收（2026-12-31，连同自动 UI `ui113-03` 与 `ui114-02` 9/9）
  - 非原地改写 NuGet 签名与校验流水线（`tools/Sign-Packages.py`），已完成自签名本地端到端演练（`sign-smoke-20261231-02`，DigiCert RFC 3161 时间戳，`nuget_org_eligible=false`）
- **尚未执行（`not_run`，需外部硬件/公共 CA 证书）**：
  - 独立干净机器验证（`CONSUME-02`；项目明确禁止使用 Windows Sandbox）
  - 面向 `8.0.1-preview.30+` 的公网受信任 CA 作者签名（当前 NuGet.org 预览包为未签名版本，待所有者接入公开 CA / Microsoft Artifact Signing / SignPath.io）

---

## 目录结构与文档导航

```text
OCCT.CSharp.Wrapper/
├── generator/               Clang AST + SWIG 生成器、生产配置与 SWIG .i 接口
│   └── config/workspace.json  默认本地工作副本缓存路径配置（.work）
├── native/                  通用 C++ 所有权/异常运行时、适配器与 OCCT 构建期源码覆盖
├── managed/                 25 个双基线（net6.0;netstandard2.0）模块类库与 Essentials / All 元包工程
├── packages/                包说明、MIT / LGPL / 第三方许可证声明
├── samples/                 5 个 PackageReference 示例应用（OCCT.CSharp.Wrapper.Samples.slnx）
├── tests/                   生成器单测、原生所有权测试与生产包消费测试套件
├── tools/                   工作副本创建、生产构建/交付、消费矩阵与自动 UI 驱动脚本
├── versions/                冻结工具链与第三方锁、工具描述模板、平台矩阵
├── docs/                    架构、进度、结构化状态、决策记录、交付与发布文档
└── .doc/                    技术实施规格书（Markdown 与同步的 Word 阅读版）
```

### 核心文档索引

- **交给 AI 开发入口**：先阅读 [AGENTS.md](AGENTS.md) 与 [AI 工作入口](docs/ai-start-here.md)。
- **当前状态与决策**：[项目进度](docs/progress.md)、[结构化状态](docs/project-state.json)、[决策记录](docs/decisions.md)。
- **技术规格与计划**：[实施规格书](.doc/OCCT.CSharp.Wrapper_Implementation_Spec.md)（[Word 阅读版](.doc/OCCT.CSharp.Wrapper_Implementation_Spec.docx)）、[实施任务](docs/implementation-plan.md)。
- **工程与发布指南**：[自动生成开发文档](docs/generator.md)、[生产交付与候选包](docs/delivery.md)、[验证规则](docs/validation.md)、[平台矩阵](docs/platforms.md)、[多平台公开分发方案](docs/distribution.md)、[代码签名指南](docs/signing.md)、[许可与发布策略](docs/release-policy.md)、[发布检查清单](docs/release-checklist.md)。

---

## 许可证与第三方声明

- **包装层源码（`OCCT.CSharp.Wrapper`）**：采用 **[MIT License](LICENSE)**（随每个 NuGet 包附带 [packages/licenses/LICENSE_MIT.txt](packages/licenses/LICENSE_MIT.txt)）。
- **随包 Open CASCADE Technology 8.0.1**：采用 **GNU LGPL 2.1 + Open CASCADE Exception**。构建期源码覆盖披露（`native/occt-patches/interface-paramset.json`）及完整对应源码交付说明见 [packages/licenses/THIRD-PARTY-NOTICES.md](packages/licenses/THIRD-PARTY-NOTICES.md) 与 [docs/release-policy.md](docs/release-policy.md)。
- **随包第三方原生依赖**（FreeType、Tcl/Tk、VTK、RapidJSON、zlib、ANGLE）：精确提交、归档 SHA-256 与许可路径见 [packages/licenses/THIRD-PARTY-NOTICES.md](packages/licenses/THIRD-PARTY-NOTICES.md)。
