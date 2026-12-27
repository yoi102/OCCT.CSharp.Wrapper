param([Parameter(Mandatory)][string]$RunDir)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
$fixtureName = [IO.Path]::GetRelativePath($root, [IO.Path]::GetFullPath($RunDir)).Replace('\','-').Replace('/','-')
$fixture = Resolve-WorkspaceChildPath "artifacts/generation-tests/$fixtureName"
if (Test-Path -LiteralPath $fixture) { throw 'Choose a new generation test directory.' }
New-Item -ItemType Directory $fixture | Out-Null
$output = "$fixture/output"
$oldSwigLib = $env:SWIG_LIB
& "$PSScriptRoot/Generate.ps1" -OutputRoot $output -RunDir "$RunDir/initial"
'stale fixture' | Set-Content "$output/csharp/Foundation/Stale.cs"
& "$PSScriptRoot/Generate.ps1" -OutputRoot $output -RunDir "$RunDir/stale"
if (Test-Path "$output/csharp/Foundation/Stale.cs") { throw 'Stale generated file survived.' }
$before = @(Get-TreeHashes $output) | ConvertTo-Json -Compress
$config = Get-Content generator/config/modules.json -Raw | ConvertFrom-Json
@('%module Broken', '%include "missing-p1-fixture.i"') | Set-Content "$fixture/broken.i"
$config.modules[1].interface = [IO.Path]::GetRelativePath($root,"$fixture/broken.i")
Save-Json $config "$fixture/broken.json"
$rejected = $false
try { & "$PSScriptRoot/Generate.ps1" -OutputRoot $output -ConfigPath "$fixture/broken.json" -RunDir "$RunDir/expected-failure" } catch { $rejected = $true }
if (!$rejected) { throw 'Broken later module was accepted.' }
if ($before -ne (@(Get-TreeHashes $output) | ConvertTo-Json -Compress)) { throw 'Failed generation changed active output.' }
$config.modules = @($config.modules[1],$config.modules[0])
Save-Json $config "$fixture/unordered.json"
$orderRejected = $false
try { & "$PSScriptRoot/Generate.ps1" -OutputRoot $output -ConfigPath "$fixture/unordered.json" -RunDir "$RunDir/expected-order-failure" } catch { $orderRejected = $_.Exception.Message -like '*Dependency must precede*' }
if (!$orderRejected) { throw 'Invalid dependency order was accepted.' }
$pathRejected = $false
try { & "$PSScriptRoot/Generate.ps1" -OutputRoot 'managed' -RunDir "$RunDir/expected-path-failure" } catch { $pathRejected = $_.Exception.Message -like '*Generation output must*' }
if (!$pathRejected -or $env:SWIG_LIB -ne $oldSwigLib) { throw 'Output protection or environment restoration failed.' }
Save-Json @{ passed=$true; checks=@('stale-file-removed','later-module-failure-preserves-active-tree','dependency-order-rejected','unsafe-output-rejected','swig-lib-restored'); expected_failures=@('expected-failure/swig-InteropProbe.log') } "$RunDir/generation-safety.json"
