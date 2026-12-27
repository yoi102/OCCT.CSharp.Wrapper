param([string]$RunDir, [switch]$ProbeOnly)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
$null = Initialize-Msvc
if (!$RunDir) { $RunDir = "reports/runs/$([DateTimeOffset]::Now.ToString('yyyyMMdd-HHmmss'))-native" }
$enabled = if ($ProbeOnly) { 'OFF' } else { 'ON' }
Invoke-Logged cmake @('--preset','win-x64-release',"-DWRAPPER_BUILD_SWIG=$enabled",'-DWRAPPER_PROFILE=Bootstrap') "$RunDir/native-configure.log"
Invoke-Logged cmake @('--build','--preset','win-x64-release') "$RunDir/native-build.log"
