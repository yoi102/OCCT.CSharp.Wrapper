<p align="center">
  <img src="packages/icon.png" alt="OCCT.CSharp.Wrapper" width="96" height="96" />
</p>

# OCCT.CSharp.Wrapper

**English** | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

Modular, SWIG-generated C# bindings for **Open CASCADE Technology (OCCT 8.0.1)** targeting **`.NET 6 / 7 / 8 / 9 / 10 / 11`**, **`.NET Standard 2.0 / 2.1`**, and **64-bit `.NET Framework 4.6.2–4.8.1`** (dual-base multi-targeting `net6.0;netstandard2.0`).

`OCCT.CSharp.Wrapper` automates the full binding pipeline—from OCCT CMake metadata and Clang AST indexing to SWIG C# code generation, plain C++ per-module native bridges (no C++/CLI), and modular NuGet packages covering all 75 upstream OCCT targets across desktop OpenGL and OpenGL ES profiles.

> **Current status**: Latest published MIT prerelease is **`8.0.1-preview.29`** (D198, dual-base `net6.0;netstandard2.0` + unified **`occt/native/`** subfolder layout with zero native DLLs/SOs in the consumer executable root + profile-scoped NuGet package IDs): all **27 / 27** packages across `win-x64` Desktop (`OCCT.Wrapper.*`), `win-x64` GLES (`OCCT.Wrapper.GLES.*`), and `linux-x64` (`OCCT.Wrapper.Linux.*`) have been published to [NuGet.org](https://www.nuget.org/) (currently unsigned; see [docs/distribution.md](docs/distribution.md)), and [GitHub Prerelease `v8.0.1-preview.29`](https://github.com/yoi102/OCCT.CSharp.Wrapper/releases/tag/v8.0.1-preview.29) provides offline per-profile feed archives plus complete LGPL 2.1 corresponding source. Both `8.0.1-preview.28` and `8.0.1-preview.29` passed 100% 3-platform local validation (including strict `REGEN-01` `15,579/15,579` zero diffs, multi-TFM `.NET 6–11` / `netstandard2.0` / `.NET Framework 4.6.2–4.8.1`, automated + owner manual `Viewer.Wpf` UI acceptance, self-hosted CI [Run `52941140174`](https://github.com/yoi102/OCCT.CSharp.Wrapper/actions/runs/52941140174), and local self-signed signing smoke `sign-smoke-20261231-02`). Remaining external gates: independent clean-machine `CONSUME-02` and publicly trusted CA author signing for `8.0.1-preview.30+` ([docs/signing.md](docs/signing.md), [docs/release-checklist.md](docs/release-checklist.md)).

---

## Highlights

- **Full OCCT 8.0.1 Coverage**: Driven by OCCT `adm/MODULES` + `PACKAGES.cmake` metadata and Clang AST analysis; desktop and GLES profiles together cover all **75** upstream targets across **25** modules (**179,602** generated, native-compiled, and managed-compiled members on `win-x64` desktop with `pending: 0`).
- **Plain C++ Bridges + Multi-TFM P/Invoke + Clean `occt/native/` Layout**: Built with **SWIG 4.5.1** and standard C++17 native bridges (`OCCT.Wrapper.<Module>.Native`), with zero C++/CLI (`/clr`) dependency. Dual-base `net6.0;netstandard2.0` packages serve `.NET 6–11+` (zero external NuGet dependencies), `.NET Standard 2.0 / 2.1` class libraries, and 64-bit `.NET Framework 4.6.2–4.8.1` (only `System.Memory 4.5.5` on `OCCT.Wrapper.Modeling` for `netstandard2.0`). All native bridges, OCCT toolkits, third-party native libraries, and `DRAWEXE` deploy cleanly into **`occt/native/`** (alongside `occt/manifests/` and `occt/<resources>/`), keeping the consumer executable root free of native DLL/SO clutter.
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
| Wrapper version | `8.0.1-preview.29` (follows frozen OCCT version + `-preview.N`) |
| Upstream OCCT | `8.0.1` (`V8.0.1`, commit `b8f597c677811d1f9f4d8a97f5ae2825c0353a42`) |
| Binding generator | `SWIG 4.5.1` (`v4.5.1`, commit `88649f559942c29a228fa783dd01581e217bcb20`) + Clang AST |
| Target frameworks | Dual-base **`net6.0;netstandard2.0`** — supports `.NET 6 / 7 / 8 / 9 / 10 / 11`, `.NET Standard 2.0 / 2.1`, and 64-bit `.NET Framework 4.6.2–4.8.1` (`Viewer.Wpf` verified `net6.0-windows`–`net11.0-windows`) |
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

> **Per-RID distribution**: Cross-RID contract comparison (`p113` vs `lp43`) confirmed platform-specific API and enum-width differences (`D3DHost`, `WNT_*`/`Xw_*`, MSVC vs Clang unscoped enum widths). Therefore `win-x64` desktop, `win-x64` GLES, and `linux-x64` are shipped as separate single-RID feeds—use one exact matching version and RID/profile throughout an application. See [packages/README.md](packages/README.md) and [docs/release-policy.md](docs/release-policy.md).

---

## Quick Start

### 1. Reference a Package

Reference the exact preview version from [NuGet.org](https://www.nuget.org/) (`win-x64` desktop prerelease) or your local candidate feed, and specify the target RID:

```xml
<!-- Modern .NET (net6.0 / net7.0 / net8.0 / net9.0 / net10.0 / net11.0) -->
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

For **64-bit `.NET Framework 4.6.2–4.8.1`** (SDK-style `PackageReference`), set `<PlatformTarget>x64</PlatformTarget>` and `<Prefer32Bit>false</Prefer32Bit>`—the package's `buildTransitive/` targets automatically deploy `occt/native/` and `occt/` resources across all supported `.NET` and `.NET Framework` targets (and reject `PlatformTarget=x86` or mismatched `RuntimeIdentifier` at build time). Class libraries can target `netstandard2.0` directly.

Or via the .NET CLI:

```powershell
dotnet add package OCCT.Wrapper.Essentials --version 8.0.1-preview.28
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

- Always call `OcctRuntime.Initialize()` once before invoking OCCT native APIs; preserve the unified `occt/` folder (`occt/native/`, `occt/manifests/`, and `occt/<resources>/`). Zero native DLLs/SOs are placed in the application root directory.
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

### Latest Locally Verified & Published Candidate: `8.0.1-preview.29` (D198, MIT, `net6.0;netstandard2.0` + `occt/native/` + Profile Package IDs)

| Profile / RID (NuGet Prefix) | Build / Matrix | Generated & Compiled Members | Verified Target Frameworks & Checks |
|---|---|---|---|
| `win-x64` Desktop (`OCCT.Wrapper.*`) | `p114` / `cp114-01` + `mtfm114-01` + `s114-01` + `ui114-02` | 179,602 (`pending: 0`; native, `net6.0`, and `netstandard2.0` all attributed) | Full sweep `cp114-01` **177,015 / 179,602** (10/10, 0 root native DLLs); strict `REGEN-01` `p114` vs `r114` **15,579 / 15,579** zero diffs; `.NET 6.0 / 7.0 / 8.0 / 9.0 / 10.0 / 11.0` (168/168, 7/7 negatives, 6× `Viewer.Wpf`); `.NET Standard 2.0` (`net48` & `net10.0` hosts); `.NET Framework 4.6.2 / 4.7.2 / 4.8 / 4.8.1`; Samples `s114-01` 5/5; Automated UI `ui114-02` **9/9** + Owner manual UI acceptance |
| `win-x64` GLES (`OCCT.Wrapper.GLES.*`) | `g89` / `c89-02` + `c89-netfx-01` | 179,194 (`pending: 0`; native, `net6.0`, `netstandard2.0`) | Full sweep `c89-02` **176,644 / 179,194** (10/10, 0 root native DLLs); `c89-netfx-01` (`netstandard2.0` + `.NET Framework 4.6.2–4.8.1`) passed |
| `linux-x64` (`OCCT.Wrapper.Linux.*`, WSL Ubuntu 24.04) | `lp44` / `lc44-01` | 179,451 (`pending: 0`; native, `net6.0`, `netstandard2.0`) | Full sweep `lc44-01` (WSLg `:0`) **177,164 / 179,451** (10/10, 7/7 negatives incl. real ARM64 ELF, 0 root `.so`); cross-RID compare (`p114` vs `lp44`, 0 `framework` diffs). Prior `8.0.1-preview.28` also completed `lc43-03` (**177,160 / 179,451**, 10/10) |

### Completed & Remaining External / Owner Gates

See [docs/release-checklist.md](docs/release-checklist.md), [docs/distribution.md](docs/distribution.md), and [docs/signing.md](docs/signing.md):

- **Completed (D198)**:
  - Manual self-hosted CI `workflow_dispatch` ([Run `52941140174`](https://github.com/yoi102/OCCT.CSharp.Wrapper/actions/runs/52941140174), `8.0.1-preview.29` `ci-52941140174-1`: 9 MIT packages, 179,602 members×3, fast consumer matrix 168/168×3 + 7/7 negatives, artifact uploaded)
  - Multi-profile public distribution: all 27 `8.0.1-preview.29` packages (`OCCT.Wrapper.*`, `OCCT.Wrapper.GLES.*`, `OCCT.Wrapper.Linux.*`) submitted to [NuGet.org](https://www.nuget.org/), plus [GitHub Prerelease `v8.0.1-preview.29`](https://github.com/yoi102/OCCT.CSharp.Wrapper/releases/tag/v8.0.1-preview.29) (and `v8.0.1-preview.28`) with offline feed archives & LGPL 2.1 corresponding source
  - Owner manual `Viewer.Wpf` UI acceptance (2026-12-31, paired with automated UI `ui113-03` & `ui114-02` 9/9)
  - Non-mutating NuGet signing & verification pipeline (`tools/Sign-Packages.py`) verified locally via self-signed smoke (`sign-smoke-20261231-02`, DigiCert RFC 3161 TSA, `nuget_org_eligible=false`)
- **Remaining (`not_run`, requires external hardware/CA certificate)**:
  - Independent clean-machine validation (`CONSUME-02`; Windows Sandbox is explicitly forbidden by project policy)
  - Publicly trusted CA NuGet author signing for `8.0.1-preview.30+` (current NuGet.org prerelease packages are unsigned; requires a CA-trusted cert / Microsoft Artifact Signing / SignPath.io)

---

## Repository Layout & Documentation

```text
OCCT.CSharp.Wrapper/
├── generator/               Clang AST + SWIG binding generator, configs, and SWIG .i interfaces
│   └── config/workspace.json  Default local workspace cache root (.work)
├── native/                  Common C++ ownership/exception runtime, adapters, and OCCT source overrides
├── managed/                 25 dual-TFM (net6.0;netstandard2.0) module libraries + Essentials & All meta-packages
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
- **Engineering & release guides**: [docs/generator.md](docs/generator.md), [docs/delivery.md](docs/delivery.md), [docs/validation.md](docs/validation.md), [docs/platforms.md](docs/platforms.md), [docs/distribution.md](docs/distribution.md), [docs/signing.md](docs/signing.md), [docs/release-policy.md](docs/release-policy.md), [docs/release-checklist.md](docs/release-checklist.md).

---

## Licensing & Third-Party Notices

- **Wrapper source code (`OCCT.CSharp.Wrapper`)**: licensed under the **[MIT License](LICENSE)** (also bundled in every NuGet package as [packages/licenses/LICENSE_MIT.txt](packages/licenses/LICENSE_MIT.txt)).
- **Open CASCADE Technology 8.0.1**: licensed under **GNU LGPL 2.1 with the Open CASCADE Exception**. Build-time source override disclosure (`native/occt-patches/interface-paramset.json`) and complete corresponding-source details are documented in [packages/licenses/THIRD-PARTY-NOTICES.md](packages/licenses/THIRD-PARTY-NOTICES.md) and [docs/release-policy.md](docs/release-policy.md).
- **Bundled third-party native dependencies** (FreeType, Tcl/Tk, VTK, RapidJSON, zlib, ANGLE): exact frozen commits, SHA-256 hashes, and license files are listed in [packages/licenses/THIRD-PARTY-NOTICES.md](packages/licenses/THIRD-PARTY-NOTICES.md).
