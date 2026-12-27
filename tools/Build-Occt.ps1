param([string]$Configuration = 'Release', [string]$RunDir)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
$null = Initialize-Msvc
if (!$RunDir) { $RunDir = "reports/runs/$([DateTimeOffset]::Now.ToString('yyyyMMdd-HHmmss'))-occt" }
$source = Join-Path $root 'external/OCCT-b8f597c677811d1f9f4d8a97f5ae2825c0353a42'
$build = Join-Path $root "artifacts/win-x64/$Configuration/occt-build"
$install = Join-Path $root "artifacts/win-x64/$Configuration/occt-install"
$args = @('-S', $source, '-B', $build, '-G', 'Ninja', "-DCMAKE_BUILD_TYPE=$Configuration", "-DINSTALL_DIR=$install",
    '-DCMAKE_POLICY_DEFAULT_CMP0091=NEW', '-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreadedDLL',
    '-DCMAKE_C_FLAGS_RELEASE=/O2 /Ob2 /DNDEBUG', '-DCMAKE_CXX_FLAGS_RELEASE=/O2 /Ob2 /DNDEBUG',
    '-DINSTALL_DIR_LAYOUT=Unix', '-DBUILD_CPP_STANDARD=C++17', '-DBUILD_LIBRARY_TYPE=Shared',
    '-DBUILD_MODULE_FoundationClasses=ON', '-DBUILD_MODULE_ModelingData=OFF', '-DBUILD_MODULE_ModelingAlgorithms=OFF',
    '-DBUILD_MODULE_Visualization=OFF', '-DBUILD_MODULE_ApplicationFramework=OFF', '-DBUILD_MODULE_DataExchange=OFF',
    '-DBUILD_MODULE_Draw=OFF', '-DUSE_TK=OFF', '-DUSE_FREETYPE=OFF', '-DUSE_TBB=OFF', '-DUSE_OPENGL=OFF',
    '-DBUILD_RELEASE_DISABLE_EXCEPTIONS=OFF', '-DBUILD_DOC_Overview=OFF', '-DBUILD_SAMPLES_QT=OFF',
    '-DINSTALL_TEST_CASES=OFF', '-DINSTALL_SAMPLES=OFF')
Invoke-Logged cmake $args "$RunDir/occt-configure.log"
Invoke-Logged cmake @('--build', $build, '--parallel', '8') "$RunDir/occt-build.log"
Invoke-Logged cmake @('--install', $build) "$RunDir/occt-install.log"
