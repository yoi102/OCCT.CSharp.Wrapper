# Production tool locks

`win-x64.lock.json` is now captured from this host and frozen. It records Python
3.12.14, Clang 22.1.3, SWIG 4.5.1, MSVC 19.44.35229, .NET SDK 10.0.402,
CMake 4.4.2, Ninja 1.13.2, the actual Windows SDK roots and source inventories.
The observed lock and help-output migration are recorded in
`reports/runs/20261023-production-tools-migration/migration.json`. This freezes
inputs; it does not establish production build or runtime acceptance.
The historical `../toolchain.lock.json` remains the Bootstrap/archive lock.
No Linux/macOS production toolchain has been captured.

For future toolchain changes, use `tools/delivery.py capture-tools` with an actual
target-host descriptor. Review the observed tool versions, executable/SDK/SWIG
library hashes, OCCT archive identity, and ABI settings. Copy the observation to
`<rid>.lock.json` and change only its status to `frozen` after accepting that input
set. `frozen` records an input decision; it does not mean a build passed. Keep the
observation and version-migration rationale. Do not create locks with guessed
hashes, empty tool lists, or values copied from another RID.

`third-party-win-x64.lock.json` freezes the enabled dependency inputs separately.
The production `occt_build` configuration explicitly selects every upstream module
and feature switch. Each enabled dependency must have a pinned official archive,
an installed file inventory, concrete CMake paths, license owners, and unique native
asset owners. Shared libraries also require matching ABI/tool locks and successful
build command evidence. The driver checks CMake's resulting cache, carries these
inputs into the ABI fingerprint, and refuses upstream/AST reuse across changes.
Input verification and dependency builds do not establish Wrapper runtime coverage.

See [delivery instructions](../../docs/delivery.md), [current progress](../../docs/progress.md)
and [platform definitions](../../docs/platforms.md) for separate current and historical
production results.
