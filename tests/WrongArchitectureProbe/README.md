# Actual wrong-architecture fixture

Source only; not built or run. After validation resumes, build this small DLL with
an explicitly selected x86 or ARM64 Windows compiler/SDK and a new output folder.
Record that toolchain, configure/build command and output SHA-256. A Visual Studio
generator can select `-A Win32`; a Ninja build needs an actual x86 compiler/SDK
environment. Never pass a target flag to an x64 compiler and assume it changed.

Pass the built DLL through `Test-ProductionConsumers.ps1 -WrongArchitectureBinary
<absolute-dll-path>`. The script requires an x86/ARM64 PE DLL, replaces a bridge
only in a new negative deployment, and updates that fixture's hash so the actual
architecture check must reject it. It does not call the foreign library. Omitting
the input leaves this case not_run and the local matrix incomplete.

Do not substitute a changed RID string or edited PE machine header for this
separately built binary. Those are different negative cases.

The same fixture now has portable export declarations for Linux and macOS.
On those platforms, build a real shared library with the other architecture's
compiler/SDK (x64 versus ARM64) into a new directory. A cross toolchain for this
negative fixture does not enable cross-compiling production OCCT. Record the
toolchain and command; Linux input must be ELF64 ET_DYN and macOS input a thin
Mach-O dylib. A universal binary is not a wrong-architecture fixture.

Pass it to `tools/Test-ProductionConsumers.py --wrong-architecture-binary
<absolute-library>`. The driver requires the same OS format and the other
architecture, preserves the original bridge in the negative copy, updates the
fixture hash, and expects the runtime's actual-architecture check to reject it
before a native call. It never loads or invokes this foreign library. No fixture
or consumer matrix has been built or executed during source development.
