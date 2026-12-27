<p align="center">
  <img src="packages/icon.png" alt="OCCT.CSharp.Wrapper" width="96" height="96" />
</p>

# OCCT.CSharp.Wrapper

[English](README.md) | **简体中文** | [日本語](README.ja.md)

面向 **.NET 10（`net10.0`）** 的 **Open CASCADE Technology（OCCT 8.0.1）** 模块化 SWIG C# 封装库。

`OCCT.CSharp.Wrapper` 提供完整的自动化绑定流水线——从 OCCT CMake 元数据与 Clang AST 索引出发，经由 SWIG C# 后端生成托管代理与纯 C++ 原生桥接层（不使用 C++/CLI），最终按功能边界打包为模块化 NuGet 包，覆盖桌面 OpenGL 与 OpenGL ES 两种后端下的全部 75 个上游 OCCT 目标。

> **当前状态**：最新通过三平台全量本机验证的 MIT 候选为 **`8.0.1-preview.25`**（Windows x64 桌面、Windows x64 GLES、Linux x64）。`win-x64` 桌面版未签名 MIT 预览包（`8.0.1-preview.25`，共 9 个包）已发布至 [NuGet.org](https://www.nuget.org/)，并同步发布 GitHub Prerelease [`v8.0.1-preview.25`](https://github.com/yoi102/OCCT.CSharp.Wrapper/releases/tag/v8.0.1-preview.25)（附上游 OCCT 8.0.1 对应源码压缩包与 `SHA256SUMS`）。独立干净系统验证、人工 WPF UI 验收、CI 执行、包签名及 GLES/Linux 独立公开分发仍作为独立门禁待执行；详见[验证状态与发布边界](#验证状态与发布边界)及 [docs/release-checklist.md](docs/release-checklist.md)。

---

## 核心特性

- **OCCT 8.0.1 全量覆盖**：联合读取 OCCT `adm/MODULES` 与 `PACKAGES.cmake` 元数据并经 Clang AST 索引；桌面与 GLES 配置并集覆盖全部 **75** 个上游目标、**25** 个模块（`win-x64` 桌面版生成、原生编译与托管编译均达 **179,602** 个成员，`pending: 0`）。
- **纯 C++ Bridge + P/Invoke**：基于 **SWIG 4.5.1** 与标准 C++17 原生桥接库（`OCCT.Wrapper.<Module>.Native`），无 C++/CLI（`/clr`）依赖，不支持旧版 .NET Framework。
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
| Wrapper 版本 | `8.0.1-preview.25`（前三段跟随冻结 OCCT，后缀 `-preview.N`） |
| 上游 OCCT | `8.0.1`（`V8.0.1`，commit `b8f597c677811d1f9f4d8a97f5ae2825c0353a42`） |
| 绑定生成器 | `SWIG 4.5.1`（`v4.5.1`，commit `88649f559942c29a228fa783dd01581e217bcb20`）+ Clang AST |
| 目标框架 | `.NET 10`（`net10.0`；WPF 示例使用 `net10.0-windows`） |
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

> **按 RID 独立分发**：跨 RID 托管契约比对（`p106` vs `lp40`）已确认各平台存在真实 API 与枚举底层宽度差异（如 `D3DHost`、`WNT_*`/`Xw_*`、MSVC 与 Clang 无作用域枚举宽度不同）。因此 `win-x64` 桌面、`win-x64` GLES 与 `linux-x64` 保持各自独立的单 RID feed——同一应用请统一使用完全一致的版本与 RID/后端配置。详见 [packages/README.md](packages/README.md) 与 [docs/release-policy.md](docs/release-policy.md)。

---

## 快速开始

### 1. 引用 NuGet 包

从 [NuGet.org](https://www.nuget.org/)（`win-x64` 桌面预览版）或本地候选 feed 引用精确版本，并显式指定目标 RID：

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <RuntimeIdentifier>win-x64</RuntimeIdentifier>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="OCCT.Wrapper.Essentials" Version="[8.0.1-preview.25]" />
  </ItemGroup>
</Project>
```

或使用 .NET CLI 安装：

```powershell
dotnet add package OCCT.Wrapper.Essentials --version 8.0.1-preview.25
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

- 调用任何 OCCT 原生 API 前须先调用 `OcctRuntime.Initialize()`；部署时保留标准 NuGet 的 `runtimes/<rid>/native` 与 `occt/` 资源目录。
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

### 最新三平台本机验证候选：`8.0.1-preview.25`（D194，MIT）

| 平台 / 配置 | 构建 / 消费矩阵 | 生成与双侧编译成员 | 运行归因成员（FDD） | 消费矩阵与附加验证 |
|---|---|---|---|---|
| `win-x64` 桌面 | `p106` / `cp106-01` | 179,602（`pending: 0`） | 177,027（98.57%） | FDD/SCD 各 169/169、GC 压力 168/168、负例 7/7、示例 `s106-01` 5/5、自动 UI `ui106-01` 9/9、严格 `REGEN-01` 15,579/15,579 零差异 |
| `win-x64` GLES | `g85` / `c85-01` | 179,194（`pending: 0`） | 176,652（98.58%） | FDD/SCD 各 169/169、GC 压力 168/168、负例 7/7 |
| `linux-x64` | `lp40` / `lc40-01`（WSLg `:0`） | 179,451（`pending: 0`） | 177,210（98.75%） | FDD/SCD 各 165/165、GC 压力 164/164、负例 7/7 |

### 尚未执行的外部 / 所有者门禁（`not_run`）

完整操作步骤见 [docs/release-checklist.md](docs/release-checklist.md)：

- 独立干净机器验证（`CONSUME-02`；项目明确禁止使用 Windows Sandbox）
- `samples/Viewer.Wpf` 人工 UI 验收
- 手动触发 CI（`.github/workflows/production-candidate.yml`，`workflow_dispatch`）
- NuGet 包代码签名（当前 `8.0.1-preview.25` 预览包为未签名版本）
- `win-x64` GLES 与 `linux-x64` 独立包源的公开分发方案

---

## 目录结构与文档导航

```text
OCCT.CSharp.Wrapper/
├── generator/               Clang AST + SWIG 生成器、生产配置与 SWIG .i 接口
│   └── config/workspace.json  默认本地工作副本缓存路径配置（.work）
├── native/                  通用 C++ 所有权/异常运行时、适配器与 OCCT 构建期源码覆盖
├── managed/                 25 个 net10.0 模块类库与 Essentials / All 元包工程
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
- **工程与发布指南**：[自动生成开发文档](docs/generator.md)、[生产交付与候选包](docs/delivery.md)、[验证规则](docs/validation.md)、[平台矩阵](docs/platforms.md)、[许可与发布策略](docs/release-policy.md)、[发布检查清单](docs/release-checklist.md)。

---

## 许可证与第三方声明

- **包装层源码（`OCCT.CSharp.Wrapper`）**：采用 **[MIT License](LICENSE)**（随每个 NuGet 包附带 [packages/licenses/LICENSE_MIT.txt](packages/licenses/LICENSE_MIT.txt)）。
- **随包 Open CASCADE Technology 8.0.1**：采用 **GNU LGPL 2.1 + Open CASCADE Exception**。构建期源码覆盖披露（`native/occt-patches/interface-paramset.json`）及完整对应源码交付说明见 [packages/licenses/THIRD-PARTY-NOTICES.md](packages/licenses/THIRD-PARTY-NOTICES.md) 与 [docs/release-policy.md](docs/release-policy.md)。
- **随包第三方原生依赖**（FreeType、Tcl/Tk、VTK、RapidJSON、zlib、ANGLE）：精确提交、归档 SHA-256 与许可路径见 [packages/licenses/THIRD-PARTY-NOTICES.md](packages/licenses/THIRD-PARTY-NOTICES.md)。
