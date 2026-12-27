# Third-Party and Source Notices

## Wrapper Project (`OCCT.CSharp.Wrapper`)

- License: **MIT License** (selected by project owner on 2026-12-25; full text in
  `LICENSE` at the repository root and bundled in every NuGet package at
  `licenses/LICENSE_MIT.txt`).
- Scope: The MIT License applies to the authored wrapper project files
  (generator rules, SWIG interfaces, C# managed glue, C++ bridge glue, build
  scripts, tests, samples, and packaging definitions). It does **not** alter,
  replace, or supersede the licenses of bundled Open CASCADE Technology (OCCT)
  or third-party native libraries listed below.

## Open CASCADE Technology (OCCT)

- Version: **OCCT 8.0.1**, commit `b8f597c677811d1f9f4d8a97f5ae2825c0353a42`.
- Copyright and license notices remain in the upstream sources.
- License: **GNU Lesser General Public License (LGPL) version 2.1 with the Open
  CASCADE exception**. Read the exact bundled `licenses/LICENSE_LGPL_21.txt` and
  `licenses/OCCT_LGPL_EXCEPTION.txt`; the exception supplements and does not
  replace the LGPL 2.1 text.
- Exact upstream source archive:
  https://github.com/Open-Cascade-SAS/OCCT/archive/b8f597c677811d1f9f4d8a97f5ae2825c0353a42.tar.gz
- Archive SHA-256:
  `DBA62B81078DD43CEC23FEBA89432BE301582341001EDAD1B93342AD8BDA35EA`.
- **Upstream source override disclosure**:
  The unmodified upstream archive above is never edited in place. During
  production OCCT builds, one explicit build-time source override is applied via
  `native/occt-patches/interface-paramset.json` (see `docs/occt-source-overrides.md`)
  to `src/DataExchange/TKXSBase/Interface/Interface_ParamSet.cxx` (transactional
  `Append` staging, checked integer arithmetic, alias snapshotting, and iterative
  chain destruction). The overridden file retains Open CASCADE SAS's original
  LGPL 2.1 + OCCT exception header and copyright notice.
- **Corresponding source delivery (LGPL 2.1 §4 / §6)**:
  1. Complete corresponding source consists of the exact OCCT 8.0.1 archive above
     plus the complete `OCCT.CSharp.Wrapper` repository source snapshot (which
     includes `native/occt-patches/interface-paramset.json`, `CMakeLists.txt`,
     `generator/`, `tools/`, and `versions/production/*.lock.json`).
  2. Every immutable release candidate preserves the complete wrapper source
     snapshot under `source/` alongside the exact upstream archive coordinates
     and SHA-256; public releases must publish the corresponding source archive
     alongside binary packages.
  3. OCCT is built and linked as shared libraries (`runtimes/<rid>/native/`),
     enabling recipients to rebuild modified OCCT libraries with the recorded
     build configuration and relink or replace the shared libraries.

## Bundled Third-Party Native Libraries

Each package that ships third-party native binaries bundles the upstream license
files under `licenses/<dependency-id>/`. Unknown third-party native imports fail
package preparation and are never copied implicitly from the host machine.

| Library | Version / Commit | Profiles / RIDs | Upstream Source Archive & SHA-256 | Bundled License Path |
|---|---|---|---|---|
| **FreeType** | `2.13.3` (`42608f77f20749dd6ddc9e0536788eaad70ea4b5`) | `win-x64`, `win-x64` GLES, `linux-x64` | https://codeload.github.com/freetype/freetype/tar.gz/42608f77f20749dd6ddc9e0536788eaad70ea4b5 (`68CE87BB59EA209EB7350F41A94A27519CE16B37011B475A1E62D4ABEE154B66`) | `licenses/freetype/` (FTL / GPLv2) |
| **Tcl** | `8.6.16` (`874e4fe4264a40c00c4db5115afba9600f9f368d`) | `win-x64`, `win-x64` GLES, `linux-x64` | https://codeload.github.com/tcltk/tcl/tar.gz/874e4fe4264a40c00c4db5115afba9600f9f368d (`98023121E91028D883C94B00C8CB1431A9F296F01692C6AF93FB5895B9C680FB`) | `licenses/tcl/` (Tcl/Tk License, compat zlib/libtommath notices) |
| **Tk** | `8.6.16` (`9ce7ed45cf35f91e8d77a0d295069f4e9af297f4`) | `win-x64`, `win-x64` GLES, `linux-x64` | https://codeload.github.com/tcltk/tk/tar.gz/9ce7ed45cf35f91e8d77a0d295069f4e9af297f4 (`76B20C3D2C7CEC9477EE14569483A54D9521C65235DE002E9B0FDC1CE2C1BF9A`) | `licenses/tk/` (Tcl/Tk License) |
| **VTK** | `9.3.0-paraview-5.12.0` (`09a76bc55b37caad94d0d8ebe865caaed1b438af`) | `win-x64`, `win-x64` GLES, `linux-x64` | https://codeload.github.com/Kitware/VTK/tar.gz/09a76bc55b37caad94d0d8ebe865caaed1b438af (`0AC2C530E6A34FF5E4B6F78741DC1EF1B0274D0B74EB4A0372DC1D79E7CFBD84`) | `licenses/vtk/` (BSD 3-Clause & VTK third-party component notices) |
| **RapidJSON** | `1.1.0` (`f54b0e47a08782a6131cc3d60f94d038fa6e0a51`, header-only) | `win-x64`, `win-x64` GLES, `linux-x64` | https://codeload.github.com/Tencent/rapidjson/tar.gz/f54b0e47a08782a6131cc3d60f94d038fa6e0a51 (`4A76453D36770C9628D7D175A2E9BACCBFBD2169CED44F0CB72E86C5F5F2F7CD`) | `licenses/rapidjson/` (MIT License) |
| **zlib** | `1.3.1` (`51b7f2abdade71cd9bb0e7a373ef2610ec6f9daf`) | `win-x64`, `win-x64` GLES | https://github.com/madler/zlib/archive/v1.3.1.tar.gz (`17E88863F3600672AB49182F217281B6FC4D3C762BDE361935E436A95214D05C`) | `licenses/zlib/` (zlib License) |
| **ANGLE** | `chromium_7258` (`d9fc4a372074b1079c193c422fc4a180e79b6636`) | `win-x64` GLES only | https://github.com/google/angle/archive/d9fc4a372074b1079c193c422fc4a180e79b6636.tar.gz (`F79FAFB41E372942F167AA7FD5C2B121BB8DFD89FD2F64B70114B40745F1CD0E`) | `licenses/gles2/` (BSD 3-Clause & ANGLE third-party notices) |

## Build Tools and Platform Prerequisites

- **SWIG 4.5.1** is used at build time to generate bindings; the SWIG
  executable is not shipped in module packages. SWIG's generated output license
  terms apply per https://www.swig.org/legal.html .
- **Clang, CMake, Ninja, Python, MSVC, and .NET SDK** are build tools and are
  not redistributed in these packages.
- **Windows VC++ Runtime**: Windows native binaries link dynamically against the
  Release MSVC CRT (`MultiThreadedDLL`). The Visual C++ x64 Redistributable is a
  target-system prerequisite and is not included by self-contained `.NET` publish.
- **Linux System Libraries**: `linux-x64` packages are built against Ubuntu
  24.04.5 LTS (`glibc 2.39`, `libstdc++` from GCC 13.3.0) and require compatible
  system libraries (and X11/OpenGL runtime libraries when using visualization).
