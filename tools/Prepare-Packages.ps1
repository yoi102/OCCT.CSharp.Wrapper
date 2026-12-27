#requires -Version 7.4
param(
    [Parameter(Mandatory)][string]$RunDir,
    [Parameter(Mandatory)][string]$Python,
    [Parameter(Mandatory)][string]$NativeRoot,
    [string]$Rid = 'win-x64',
    [string]$Configuration = 'Release'
)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
$runAbsolute = Resolve-WorkspaceChildPath $RunDir
$bindings = Resolve-WorkspaceChildPath "artifacts/bindings/$(Split-Path $runAbsolute -Leaf)"
$packaging = Resolve-WorkspaceChildPath "artifacts/packaging/$Rid/$Configuration/$(Split-Path $runAbsolute -Leaf)"
$feed = Resolve-WorkspaceChildPath "artifacts/packages/$(Split-Path $runAbsolute -Leaf)/production-feed"
if ((Test-Path -LiteralPath $packaging) -or (Test-Path -LiteralPath $feed)) { throw 'Per-run packaging/feed output already exists.' }
$oldPythonPath = $env:PYTHONPATH
try {
    $env:PYTHONPATH = Join-Path $root 'generator'
    Invoke-Logged $Python @('-m','occtwrap','package','--workspace',$root,'--config',"$runAbsolute/production-config.json",'--output',$bindings,'--native-root',$NativeRoot,'--package-output',$packaging,'--rid',$Rid,'--configuration',$Configuration) "$runAbsolute/prepare-production-packages.log"
} finally { $env:PYTHONPATH = $oldPythonPath }
$plan = Get-Content "$packaging/packaging-plan.json" -Raw | ConvertFrom-Json
# One nupkg per package group, packed through the project of its lead module.
foreach ($package in $plan.packages) {
    Invoke-Logged dotnet @('pack',$package.project,'-c',$Configuration,'--no-build','-p:WrapperProfile=Production',"-p:WrapperRid=$Rid","-p:NuspecFile=$($package.nuspec)",'-o',$feed) "$runAbsolute/pack-$($package.package).log"
}
Copy-Item "$packaging/packaging-plan.json" "$runAbsolute/production-packaging-plan.json"
Save-Json @{feed=$feed; profile='Production'; consumption_validation='not_run'; public_release='not_run'} "$runAbsolute/production-feed.json"
