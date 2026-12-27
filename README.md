<p align="center">
  <img src="packages/icon.png" alt="OCCT.CSharp.Wrapper" width="96" height="96" />
</p>

# OCCT.CSharp.Wrapper

**English** | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

Modular, SWIG-generated C# bindings for **Open CASCADE Technology (OCCT 8.0.1)** targeting **.NET 10 (`net10.0`)**.

`OCCT.CSharp.Wrapper` automates the full binding pipeline—from OCCT CMake metadata and Clang AST indexing to SWIG C# code generation, plain C++ per-module native bridges (no C++/CLI), and modular NuGet packages covering all 75 upstream OCCT targets across desktop OpenGL and OpenGL ES profiles.

> **Current status**: Latest locally verified three-platform MIT candidate is **`8.0.1-preview.25`** (Windows x64 desktop, Windows x64 GLES, and Linux x64). Unsigned `win-x64` desktop prerelease packages (`8.0.1-preview.25`, 9 packages) are published on [NuGet.org](https://www.nuget.org/) alongside GitHub Prerelease [`v8.0.1-preview.25`](https://github.com/yoi102/OCCT.CSharp.Wrapper/releases/tag/v8.0.1-preview.25) (with upstream OCCT 8.0.1 source archive and `SHA256SUMS`). Independent clean-machine validation, manual WPF UI acceptance, CI execution, package signing, and separate GLES/Linux public feeds remain open release gates; see [Verification Status](#verification-status--release-boundaries) and [docs/release-checklist.md](docs/release-checklist.md).

---

## Highlights

- **Full OCCT 8.0.1 Coverage**: Driven by OCCT `adm/MODULES` + `PACKAGES.cmake` metadata and Clang AST analysis; desktop and GLES profiles together cover all **75** upstream targets across **25** modules (**179,602** generated, native-compiled, and managed-compiled members on `win-x64` desktop with `pending: 0`).
- **Plain C++ Bridges + P/Invoke**: Built with **SWIG 4.5.1** and standard C++17 native bridges (`OCCT.Wrapper.<Module>.Native`), with zero C++/CLI (`/clr`) dependency and no .NET Framework target.
- **Deterministic Ownership & Safety**:
  - `Handle_<T>` proxies manage OCCT intrusive handles without directly deleting `Standard_Transient`.
  - Value returns copy safely; mutable references, borrowed views, retained references, and C# delegate-backed evaluator callbacks follow explicit lifetime rules.
  - Native exceptions are translated across every P/Invoke entry point; `Dispose()` is idempotent and rejects post-dispose usage before touching native memory.
- **Modular NuGet Packaging**: 25 module assemblies and bridges are distributed as **7** functional NuGet packages plus **2** dependency-only meta-packages (`Essentials` and `All`), while keeping all public types in the unified `OCCT` namespace.
- **Portable, Configurable Workspace**: Local isolated build/test runs default to `.work/` inside this repository folder and can be relocated via CLI flag, environment variable, or a git-ignored config file.

---

## Technical Baseline

| Item | Baseline |
|---|---|
| Wrapper version | `8.0.1-preview.25` (follows frozen OCCT version + `-preview.N`) |
| Upstream OCCT | `8.0.1` (`V8.0.1`, commit `b8f597c677811d1f9f4d8a97f5ae2825c0353a42`) |
| Binding generator | `SWIG 4.5.1` (`v4.5.1`, commit `88649f559942c29a228fa783dd01581e217bcb20`) + Clang AST |
| Target framework | `.NET 10` (`net10.0`; WPF sample uses `net10.0-windows`) |
| C++ standard | `C++17` (Release, dynamic CRT on Windows) |
| Verified local RIDs | `win-x64` (Desktop OpenGL & GLES), `linux-x64` (Ubuntu 24.04 / glibc 2.39 baseline) |
| Planned RIDs (not yet validated) | `linux-arm64`, `osx-x64`, `osx-arm64` |
| Wrapper license | **MIT** ([LICENSE](LICENSE)) — bundled OCCT is **GNU LGPL 2.1 + OCCT Exception** |

---

## NuGet Package Layout

Modules remain the unit of SWIG generation, type ownership, managed assemblies, and native bridges; NuGet packages group modules along product boundaries without duplicating any native DLL/SO or resource file.

| NuGet Package | Included Modules | Typical Use |
|---|---|---|
| `OCCT.Wrapper.Modeling` | `Foundation`, `Geometry`, `Topology`, `Modeling`, `Mesh` | Core math, curves/surfaces, B-Rep modeling, booleans, meshing |
| `OCCT.Wrapper.Visualization` | `Visualization`, `MeshVS` | AIS, V3d, Graphic3d, mesh presentation |
| `OCCT.Wrapper.Rendering` | `Rendering`, `D3DHost` *(win-x64 desktop)* / `Rendering` *(GLES & linux-x64)* | OpenGL / GLES rendering backend |
| `OCCT.Wrapper.OCAF` | `OCAF`, `TObj` | Document framework, labels, attributes, transactions, persistence |
| `OCCT.Wrapper.DataExchange` | `DataExchange`, `STEP`, `XDE`, `IGES`, `STL`, `VRML`, `OBJ`, `PLY`, `GLTF`, `MeshExchange`, `Cascade`, `Express` | CAD/mesh import & export, XDE assemblies |
| `OCCT.Wrapper.IVtk` | `IVtk` | VTK 9.3 visualization integration |
| `OCCT.Wrapper.Draw` | `Draw` | OCCT Draw test harness (`DRAWEXE`) |
| `OCCT.Wrapper.Essentials` *(meta)* | Depends on `Modeling`, `Visualization`, `Rendering`, `OCAF`, `DataExchange` | Recommended default for typical CAD apps (excludes VTK & Draw) |
| `OCCT.Wrapper.All` *(meta)* | Depends on `Essentials`, `IVtk`, `Draw` | Complete OCCT module set |

> **Per-RID distribution**: Cross-RID contract comparison (`p106` vs `lp40`) confirmed platform-specific API and enum-width differences (`D3DHost`, `WNT_*`/`Xw_*`, MSVC vs Clang unscoped enum widths). Therefore `win-x64` desktop, `win-x64` GLES, and `linux-x64` are shipped as separate single-RID feeds—use one exact matching version and RID/profile throughout an application. See [packages/README.md](packages/README.md) and [docs/release-policy.md](docs/release-policy.md).

---

## Quick Start

### 1. Reference a Package

Reference the exact preview version from [NuGet.org](https://www.nuget.org/) (`win-x64` desktop prerelease) or your local candidate feed, and specify the target RID:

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

Or via the .NET CLI:

```powershell
dotnet add package OCCT.Wrapper.Essentials --version 8.0.1-preview.25
```

### 2. Minimal C# Example (Create a Box and Export STEP)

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

### Runtime Notes

- Always call `OcctRuntime.Initialize()` once before invoking OCCT native APIs; preserve standard NuGet `runtimes/<rid>/native` and `occt/` resource assets.
- Always `Dispose()` owning proxies (for example via `using`). Concurrent method calls and `Dispose()` on the same proxy instance are not supported.
- **Windows prerequisite**: Target machines require the **Microsoft Visual C++ x64 Runtime** even for self-contained `.NET` deployments.
- **Linux prerequisite**: `linux-x64` packages target Ubuntu 24.04 (`glibc 2.39` / `libstdc++`).

---

## Samples

The standalone sample solution [OCCT.CSharp.Wrapper.Samples.slnx](OCCT.CSharp.Wrapper.Samples.slnx) consumes built `.nupkg` packages directly via `PackageReference` (never via `ProjectReference` or copied private DLLs):

| Sample | Target | Description |
|---|---|---|
| [samples/ModelingStep](samples/ModelingStep) | `net10.0` / `win-x64` | Builds a 10×20×30 box, validates geometry & volume, exports STEP |
| [samples/XdeAssembly](samples/XdeAssembly) | `net10.0` / `win-x64` | Multi-instance XDE assembly with names, colors, locations, and STEPCAF export |
| [samples/MeshExport](samples/MeshExport) | `net10.0` (default `win-x64`) | Meshes a box or imported STEP file and exports OBJ |
| [samples/EssentialsSuite](samples/EssentialsSuite) | `net10.0` / `win-x64` | References only `OCCT.Wrapper.Essentials`; exercises 23 modules, STEP round-trip, mesh, and OpenGL viewer context |
| [samples/Viewer.Wpf](samples/Viewer.Wpf) | `net10.0-windows` / `win-x64` | WPF `Viewport3D` viewer with background STEP loading, rotation, zoom, and fit |

See [samples/README.md](samples/README.md) for restore/publish/run commands and viewer lifecycle notes.

---

## Building from Source

### Configurable Local Workspace / Cache Directory

Isolated build copies, caches, and large intermediate outputs **default to `.work/` inside this repository folder** (configured in [generator/config/workspace.json](generator/config/workspace.json), ignored by `.gitignore`, and excluded from `source_inventory`), rather than any hardcoded drive letter.

You can relocate the workspace/cache root at any time (for example, to another drive or a shorter path on Windows). Resolution priority (highest to lowest):

1. **CLI flag**: `--cache-root <path>` (or explicit `--output <path>`) on `tools/New-LocalWorkspace.py`
2. **Environment variable**: `OCCTWRAP_CACHE_ROOT`
3. **Local override config file (git-ignored)**: `artifacts/local-workspace.json` (or a custom file via `OCCTWRAP_WORKSPACE_CONFIG`):
   ```json
   {
     "cache_root": "D:/work/occt-wrapper"
   }
   ```
4. **Repository default**: [generator/config/workspace.json](generator/config/workspace.json) (`"cache_root": ".work"`, resolved relative to the repository root)

> **Windows path-length tip**: Full OCCT + SWIG builds generate deeply nested paths. If Windows long paths (`LongPathsEnabled`) are disabled, use short `--run-id` names (such as `w01`) or configure `OCCTWRAP_CACHE_ROOT` / `artifacts/local-workspace.json` to a short directory path.

### Prerequisites

- **Windows (`win-x64`)**: PowerShell 7.4+, `.NET SDK 10.0.402`, MSVC v143 (`14.44`), Windows SDK `10.0.26100.0`, CMake `4.4.2`, Ninja `1.13.2`, Clang, Python 3.12, SWIG 4.5.1. Frozen inputs: [versions/production/win-x64.lock.json](versions/production/win-x64.lock.json).
- **Linux (`linux-x64`)**: POSIX `sh`, `.NET SDK 10.0.402`, Clang + LLD, Ubuntu 24.04 sysroot, CMake, Ninja, Python 3.12, SWIG 4.5.1. Frozen inputs: [versions/production/linux-x64.lock.json](versions/production/linux-x64.lock.json).
- Each build machine supplies its own explicit tool descriptor JSON (see templates in `versions/tool-descriptor.*.example.json`) and verifies against the frozen toolchain lock via `tools/delivery.py capture-tools`; tools are never auto-frozen.

### Production Build Commands

**Windows (PowerShell 7.4+):**

```powershell
# 1. Create an isolated workspace copy (defaults to <repo>/.work/<run-id>/workspace)
& <python-path> ./tools/New-LocalWorkspace.py --run-id <run-id>

# Optional: use a custom cache directory via CLI or environment variable
# $env:OCCTWRAP_CACHE_ROOT = 'D:/work/occt-wrapper'
# & <python-path> ./tools/New-LocalWorkspace.py --cache-root D:/work/occt-wrapper --run-id <run-id>

# 2. Enter the prepared workspace and run Production Pack (desktop OpenGL)
Set-Location ./.work/<run-id>/workspace
pwsh -NoProfile -File ./build.ps1 `
  -Profile Production -Action Pack -Modules All `
  -Python <python-path> `
  -ToolDescriptor <local-tool-descriptor.json> `
  -ToolchainLock versions/production/win-x64.lock.json `
  -RunId <run-id>

# For Windows GLES backend, pass:
# -ProductionConfig generator/config/production-gles.json
```

**Linux (`linux-x64`):**

```sh
python3 ./tools/New-LocalWorkspace.py --run-id <run-id>
cd ./.work/<run-id>/workspace
OCCTWRAP_PYTHON=/absolute/path/to/python3 sh ./build.sh \
  --config generator/config/production-linux-x64.json \
  --descriptor /absolute/path/to/linux-tool-descriptor.json \
  --tool-lock versions/production/linux-x64.lock.json \
  --run-id <run-id> --action Pack
```

- `build.ps1` / `build.sh` verify frozen inputs, build & install OCCT, run Clang AST indexing and SWIG, compile native bridges and managed assemblies, run binary/package inspections, and pack the 9 `.nupkg` files under `artifacts/production/<rid>/<run-id>/feed/`. Logs are written under `reports/runs/<run-id>/`.
- Package consumption matrices (`tools/Test-ProductionConsumers.ps1` / `tools/Test-ProductionConsumers.py`), samples (`tools/Test-ProductionSamples.py`), and immutable candidate assembly (`tools/delivery.py candidate`) are separate explicit commands. See [docs/delivery.md](docs/delivery.md) and [docs/generator.md](docs/generator.md).
- Do not hand-edit `generated/`; fix generator rules, `.i` interfaces, typemaps, or native adapters and regenerate.
- Open [OCCT.CSharp.Wrapper.sln](OCCT.CSharp.Wrapper.sln) for the 27-project production layout; the historical 5-project P0/P1 bootstrap probe is preserved separately in [OCCT.CSharp.Wrapper.Bootstrap.sln](OCCT.CSharp.Wrapper.Bootstrap.sln) (`-Profile Bootstrap`).

### Generator Unit Tests

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = '0'
& <python-path> -m unittest discover -s tests/Generator.Tests -p "test_*.py"
```

---

## Verification Status & Release Boundaries

Verification layers are tracked independently—generation, compilation, local package consumption, clean-machine testing, UI acceptance, CI, and public release are never conflated.

### Latest Locally Verified Candidate: `8.0.1-preview.25` (D194, MIT)

| Profile / RID | Build / Matrix | Generated & Compiled Members | Runtime-Attributed (FDD) | Consumer Matrix & Additional Checks |
|---|---|---|---|---|
| `win-x64` Desktop | `p106` / `cp106-01` | 179,602 (`pending: 0`) | 177,027 (98.57%) | FDD/SCD 169/169, GC-stress 168/168, Negatives 7/7, Samples `s106-01` 5/5, Automated UI `ui106-01` 9/9, Strict `REGEN-01` 15,579/15,579 exact bytes |
| `win-x64` GLES | `g85` / `c85-01` | 179,194 (`pending: 0`) | 176,652 (98.58%) | FDD/SCD 169/169, GC-stress 168/168, Negatives 7/7 |
| `linux-x64` | `lp40` / `lc40-01` (WSLg `:0`) | 179,451 (`pending: 0`) | 177,210 (98.75%) | FDD/SCD 165/165, GC-stress 164/164, Negatives 7/7 |

### Remaining External / Owner Gates (`not_run`)

See [docs/release-checklist.md](docs/release-checklist.md) for the step-by-step checklist:

- Independent clean-machine validation (`CONSUME-02`; Windows Sandbox is explicitly forbidden by project policy)
- Manual human UI acceptance of `samples/Viewer.Wpf`
- Manual CI run via `.github/workflows/production-candidate.yml` (`workflow_dispatch`)
- NuGet package code signing (current `8.0.1-preview.25` NuGet.org prerelease packages are unsigned)
- Separate public distribution channel for `win-x64` GLES and `linux-x64` feeds

---

## Repository Layout & Documentation

```text
OCCT.CSharp.Wrapper/
├── generator/               Clang AST + SWIG binding generator, configs, and SWIG .i interfaces
│   └── config/workspace.json  Default local workspace cache root (.work)
├── native/                  Common C++ ownership/exception runtime, adapters, and OCCT source overrides
├── managed/                 25 net10.0 module class libraries + Essentials & All meta-packages
├── packages/                Package README, MIT/LGPL/third-party license notices
├── samples/                 5 PackageReference sample apps (OCCT.CSharp.Wrapper.Samples.slnx)
├── tests/                   Generator unit tests, native ownership tests, and production consumer suite
├── tools/                   Workspace creation, production build/delivery, consumer & UI test drivers
├── versions/                Frozen toolchain & third-party locks, descriptor templates, platform matrix
├── docs/                    Architecture, progress, state JSON, decisions, delivery & release guides
└── .doc/                    Technical implementation specification (Markdown & synchronized Word copy)
```

### Key Documents

- **For AI contributors**: start with [AGENTS.md](AGENTS.md) and [docs/ai-start-here.md](docs/ai-start-here.md).
- **Live status & history**: [docs/progress.md](docs/progress.md), [docs/project-state.json](docs/project-state.json), [docs/decisions.md](docs/decisions.md).
- **Technical specification**: [.doc/OCCT.CSharp.Wrapper_Implementation_Spec.md](.doc/OCCT.CSharp.Wrapper_Implementation_Spec.md) ([Word copy](.doc/OCCT.CSharp.Wrapper_Implementation_Spec.docx)) and [docs/implementation-plan.md](docs/implementation-plan.md).
- **Engineering & release guides**: [docs/generator.md](docs/generator.md), [docs/delivery.md](docs/delivery.md), [docs/validation.md](docs/validation.md), [docs/platforms.md](docs/platforms.md), [docs/release-policy.md](docs/release-policy.md), [docs/release-checklist.md](docs/release-checklist.md).

---

## Licensing & Third-Party Notices

- **Wrapper source code (`OCCT.CSharp.Wrapper`)**: licensed under the **[MIT License](LICENSE)** (also bundled in every NuGet package as [packages/licenses/LICENSE_MIT.txt](packages/licenses/LICENSE_MIT.txt)).
- **Open CASCADE Technology 8.0.1**: licensed under **GNU LGPL 2.1 with the Open CASCADE Exception**. Build-time source override disclosure (`native/occt-patches/interface-paramset.json`) and complete corresponding-source details are documented in [packages/licenses/THIRD-PARTY-NOTICES.md](packages/licenses/THIRD-PARTY-NOTICES.md) and [docs/release-policy.md](docs/release-policy.md).
- **Bundled third-party native dependencies** (FreeType, Tcl/Tk, VTK, RapidJSON, zlib, ANGLE): exact frozen commits, SHA-256 hashes, and license files are listed in [packages/licenses/THIRD-PARTY-NOTICES.md](packages/licenses/THIRD-PARTY-NOTICES.md).
