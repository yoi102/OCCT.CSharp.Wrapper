#requires -Version 7.4
[CmdletBinding()]
param(
    [ValidateSet('Release')][string]$Configuration = 'Release',
    [ValidateSet('win-x64')][string]$Rid = 'win-x64',
    [string[]]$Modules = @('All'),
    [ValidateSet('Production','Bootstrap')][string]$Profile = 'Production',
    [ValidateSet('Generate','Build','Pack')][string]$Action = 'Build',
    [string]$Python = $env:OCCTWRAP_PYTHON,
    [string]$Clang = 'clang++',
    [string]$ToolDescriptor = $env:OCCTWRAP_TOOL_DESCRIPTOR,
    [string]$ToolchainLock = 'versions/production/win-x64.lock.json',
    [string]$ProductionConfig = 'generator/config/production.json',
    [string]$RunId = ([DateTimeOffset]::UtcNow.ToOffset([TimeSpan]::FromHours(9)).ToString('yyyyMMdd-HHmmss') + '-p0p1-win-x64'),
    [ValidateRange(1,8)][int]$Jobs = 2,
    [ValidateRange(1,2)][int]$SwigJobs = 1,
    [string]$ReuseOcctRun = $env:OCCTWRAP_REUSE_OCCT_RUN,
    [string]$ReplayAstRun = $env:OCCTWRAP_REPLAY_AST_RUN,
    [switch]$RequireAllGates
)
. "$PSScriptRoot/tools/Build.Common.ps1"
Set-Location $PSScriptRoot
if ($RunId -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]*$') { throw 'RunId must be a simple directory name.' }
$runDir = "reports/runs/$RunId"
if (Test-Path $runDir) { throw 'Choose a new RunId; existing run evidence must not be overwritten.' }
if ($Profile -eq 'Production') {
    if (!$Python -or !$ToolDescriptor) { throw 'Production requires -Python and -ToolDescriptor with a frozen -ToolchainLock. See docs/delivery.md. No tools are auto-frozen.' }
    if ($PSBoundParameters.ContainsKey('Clang')) { throw 'Set the Clang path in -ToolDescriptor; a standalone -Clang cannot identify the complete production toolchain.' }
    if ($Modules.Count -ne 1 -or $Modules[0] -ne 'All') { throw 'Production builds the complete configured module group; use -Modules All.' }
    & "$PSScriptRoot/tools/Build-Production.ps1" -RunId $RunId -Python $Python -ToolDescriptor $ToolDescriptor -ToolchainLock $ToolchainLock -ProductionConfig $ProductionConfig -Configuration $Configuration -Rid $Rid -Action $Action -Jobs $Jobs -SwigJobs $SwigJobs -ReuseOcctRun $ReuseOcctRun -ReplayAstRun $ReplayAstRun
    if ($RequireAllGates) { throw 'Production runtime, consumption, clean-system and platform gates are separate; see the run record.' }
    return
}
New-Item -ItemType Directory $runDir | Out-Null
try {
    & ./tools/Initialize-Dependencies.ps1 -RunDir $runDir
    if (!(Test-Path external/swig-4.5.1-install/bin/swig.exe)) { & ./tools/Build-Swig.ps1 -RunDir $runDir }
    & ./tools/Get-Environment.ps1 -RunDir $runDir
    & ./tools/Test-FailurePropagation.ps1 -RunDir "$runDir/failure-propagation"
    & ./tools/Test-GenerationSafety.ps1 -RunDir "$runDir/generation-safety"
    & ./tools/Build-Occt.ps1 -Configuration $Configuration -RunDir $runDir
    & ./tools/Generate.ps1 -RunDir $runDir
    & ./tools/Build-Native.ps1 -RunDir $runDir
    Invoke-Logged dotnet @('build','OCCT.CSharp.Wrapper.Bootstrap.sln','-c',$Configuration,'--nologo','-p:WrapperProfile=Bootstrap') "$runDir/managed-build.log"
    Invoke-Logged dotnet @('tests/NativeLoadProbe/bin/Release/net10.0/NativeLoadProbe.dll') "$runDir/p0-probe.log"
    Invoke-Logged dotnet @('tests/Foundation.Tests/bin/Release/net10.0/Foundation.Tests.dll',"$PSScriptRoot/$runDir/foundation-results.json") "$runDir/foundation-tests.log"
    Invoke-Logged dotnet @('samples/FoundationSmoke/bin/Release/net10.0/FoundationSmoke.dll') "$runDir/sample.log"
    $feed = Resolve-WorkspaceChildPath "artifacts/packages/$RunId/feed"
    if (Test-Path -LiteralPath $feed) { throw 'Per-run package feed already exists.' }
    Invoke-Logged dotnet @('pack','managed/OCCT.Wrapper.Foundation','-c',$Configuration,'--no-build','-p:WrapperProfile=Bootstrap','-o',$feed) "$runDir/pack-foundation.log"
    Invoke-Logged dotnet @('pack','tests/InteropProbe','-c',$Configuration,'--no-build','-p:WrapperProfile=Bootstrap','-o',$feed) "$runDir/pack-probe.log"
    & ./tools/Test-PackageConsumer.ps1 -RunDir $runDir -Feed $feed
    & ./tools/Test-Regeneration.ps1 -RunDir $runDir
    & ./tools/New-AcceptanceKit.ps1 -RunDir $runDir
    & ./tools/Collect-Reports.ps1 -RunDir $runDir -Feed $feed
    New-Item -ItemType Directory -Force artifacts/feed | Out-Null
    Copy-Item -LiteralPath @(Get-ChildItem $feed -Filter '*.nupkg' | ForEach-Object FullName) -Destination artifacts/feed
    Write-Host 'Local P0/P1 implementation checks completed. Clean-system validation is deferred by user instruction.'
    if ($RequireAllGates) { throw 'Strict P1 gate is incomplete: clean-system validation is deferred by user.' }
} catch {
    $_ | Out-String | Set-Content -Encoding utf8 "$runDir/failure.log"
    throw
}
