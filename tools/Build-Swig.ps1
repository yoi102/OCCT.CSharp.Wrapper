param([string]$RunDir)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
$null = Initialize-Msvc
if (!$RunDir) { $RunDir = "reports/runs/$([DateTimeOffset]::Now.ToString('yyyyMMdd-HHmmss'))-swig" }
$source = Join-Path $root 'external/swig-88649f559942c29a228fa783dd01581e217bcb20'
$build = Join-Path $root 'artifacts/tools/swig-build'
$install = Join-Path $root 'external/swig-4.5.1-install'
$bison = Join-Path $root 'external/winflexbison-2.5.25/win_bison.exe'
Invoke-Logged cmake @('-S', $source, '-B', $build, '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release',
    "-DCMAKE_INSTALL_PREFIX=$install", '-DWITH_PCRE=OFF', "-DBISON_EXECUTABLE=$bison") "$RunDir/swig-configure.log"
Invoke-Logged cmake @('--build', $build, '--parallel', '8') "$RunDir/swig-build.log"
Invoke-Logged cmake @('--install', $build) "$RunDir/swig-install.log"
Invoke-Logged "$install/bin/swig.exe" @('-version') "$RunDir/swig-version.log"
