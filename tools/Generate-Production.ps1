#requires -Version 7.4
param(
    [Parameter(Mandatory)][string]$RunDir,
    [Parameter(Mandatory)][string]$Python,
    [string]$Clang = 'clang++',
    [string]$ConfigPath = 'generator/config/production.json',
    [ValidateRange(1,8)][int]$Jobs = 1
)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
$runAbsolute = Resolve-WorkspaceChildPath $RunDir
$output = Resolve-WorkspaceChildPath "artifacts/bindings/$(Split-Path $runAbsolute -Leaf)"
if (Test-Path -LiteralPath $output) { throw 'Choose a new run ID; binding inputs and failures must not be overwritten.' }
$swig = Join-Path $root 'external/swig-4.5.1-install/bin/swig.exe'
$library = Join-Path $root 'external/swig-4.5.1-install/bin/Lib'
$oldPythonPath = $env:PYTHONPATH
try {
    $env:PYTHONPATH = Join-Path $root 'generator'
    Invoke-Logged $Python @('-m','occtwrap','all','--workspace',$root,'--config',$ConfigPath,'--output',$output,'--clang',$Clang,'--swig',$swig,'--swig-lib',$library,'--jobs',"$Jobs") "$runAbsolute/production-generation.log"
} finally { $env:PYTHONPATH = $oldPythonPath }
Copy-Item "$output/binding-plan.json" "$runAbsolute/binding-plan.json"
Copy-Item "$output/generation.json" "$runAbsolute/production-generation.json"
