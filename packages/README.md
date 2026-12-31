# OCCT.CSharp.Wrapper NuGet Packages

SWIG-generated Open CASCADE Technology (OCCT 8.0.1) bindings targeting **`net6.0`** and **`netstandard2.0`** — supporting **.NET 6 / 7 / 8 / 9 / 10 / 11+**, **.NET Standard 2.0 / 2.1**, and **.NET Framework 4.6.2 / 4.7 / 4.7.1 / 4.7.2 / 4.8 / 4.8.1** (64-bit x64).
Production **8.0.1-preview.28** ships seven product packages (covering 25 module
assemblies and their native bridges) plus two dependency-only meta-packages:

- `OCCT.Wrapper.Modeling`: Foundation, Geometry, Topology, Modeling, Mesh
- `OCCT.Wrapper.Visualization`: Visualization, MeshVS
- `OCCT.Wrapper.Rendering`: Rendering, D3DHost (desktop `win-x64`) / Rendering (GLES & `linux-x64`)
- `OCCT.Wrapper.OCAF`: OCAF, TObj
- `OCCT.Wrapper.DataExchange`: DataExchange, STEP, XDE, IGES, STL, VRML, OBJ, PLY,
  GLTF, MeshExchange, Cascade, Express
- `OCCT.Wrapper.IVtk`: VTK integration
- `OCCT.Wrapper.Draw`: Draw test harness (`DRAWEXE`)

Two dependency-only meta-packages select common sets:
- `OCCT.Wrapper.Essentials`: Modeling, Visualization, Rendering, OCAF, DataExchange
- `OCCT.Wrapper.All`: Essentials, IVtk, Draw

All public types live in the `OCCT` namespace regardless of package split.

## Usage Requirements

- Use **one exact matching version and RID/profile** across an application.
  `win-x64` desktop, `win-x64` GLES, and `linux-x64` candidates are distributed
  as separate single-RID feeds because platform-specific modules (`D3DHost`,
  `WNT_*`/`Xw_*`) and compiler enum underlying widths differ across platforms.
- Call `OCCT.OcctRuntime.Initialize()` before native OCCT operations, preserve
  the unified `occt/` folder (`occt/native/` for all native bridges, OCCT
  toolkits, third-party native libraries, and `DRAWEXE`; `occt/manifests/` and
  `occt/<resources>/` for manifests and resources), and `Dispose()` owning
  proxies when finished. Native binaries are deployed cleanly under
  `occt/native/` rather than cluttering the executable root directory.
- On **.NET Framework 4.6.2–4.8.1** (`win-x64`), set `<PlatformTarget>x64</PlatformTarget>`
  and `<Prefer32Bit>false</Prefer32Bit>` (or pass `-r win-x64`). The bundled
  `buildTransitive/` and `build/` `.targets` automatically deploy `occt/native/`
  and `occt/` resources into the output directory across all supported `.NET`
  and `.NET Framework` targets (and reject `PlatformTarget=x86` at build time).
  The `netstandard2.0` target depends only on `System.Memory 4.5.5` (for `Span<double>`
  evaluator callbacks); the `net6.0` target has zero external NuGet dependencies.
- Concurrent method calls and `Dispose()` on the same proxy instance are not
  supported.
- Windows native binaries require the **Microsoft Visual C++ x64 Runtime** even
  for self-contained `.NET` deployments. Linux `linux-x64` packages target
  `glibc 2.39` / `libstdc++` (Ubuntu 24.04 baseline).

## Licensing and Notices

- **Wrapper code (`OCCT.CSharp.Wrapper`)**: **MIT License** — see bundled
  `licenses/LICENSE_MIT.txt`.
- **Bundled Open CASCADE Technology (OCCT 8.0.1)**: **GNU LGPL 2.1 with the Open
  CASCADE exception** — see bundled `licenses/LICENSE_LGPL_21.txt`,
  `licenses/OCCT_LGPL_EXCEPTION.txt`, and `licenses/THIRD-PARTY-NOTICES.md`
  (including the `Interface_ParamSet` build-time override disclosure and
  corresponding source details).
- **Bundled third-party native libraries** (FreeType, Tcl/Tk, VTK, zlib, ANGLE):
  see `licenses/THIRD-PARTY-NOTICES.md` and `licenses/<library>/`.

See each candidate's independent evidence reports for local, clean-system, UI,
and CI verification status.

Historical `0.1.0-preview.1` contains only curated `gp_Pnt`/`gp_Vec` Bootstrap
bindings (`InteropProbe` is an internal test artifact, not a product module).
