#requires -Version 7.4
param(
    [Parameter(Mandatory)][string]$RunId,
    [Parameter(Mandatory)][string]$Python,
    [Parameter(Mandatory)][string]$ToolDescriptor,
    [Parameter(Mandatory)][string]$ToolchainLock,
    [string]$ProductionConfig = 'generator/config/production.json',
    [ValidateSet('Release')][string]$Configuration = 'Release',
    [ValidateSet('win-x64')][string]$Rid = 'win-x64',
    [ValidateSet('Generate','Build','Pack')][string]$Action = 'Build',
    [ValidateRange(1,8)][int]$Jobs = 2,
    [ValidateRange(1,2)][int]$SwigJobs = 1,
    [string]$ReuseOcctRun,
    [string]$ReplayAstRun
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$descriptor = Get-Content -LiteralPath $ToolDescriptor -Raw | ConvertFrom-Json
if ($descriptor.rid -ne $Rid) { throw 'Tool descriptor RID differs from the requested build.' }
# Compiler/SDK paths come from the descriptor, not a floating VS installation.
$prodArgs = @(
    "$PSScriptRoot/production.py",
    '--workspace', $root,
    '--config', $ProductionConfig,
    '--descriptor', $ToolDescriptor,
    '--tool-lock', $ToolchainLock,
    '--run-id', $RunId,
    '--action', $Action,
    '--jobs', "$Jobs",
    '--swig-jobs', "$SwigJobs"
)
if ($ReuseOcctRun) { $prodArgs += @('--reuse-occt-run', $ReuseOcctRun) }
if ($ReplayAstRun) { $prodArgs += @('--replay-ast-run', $ReplayAstRun) }
& $Python @prodArgs
if ($LASTEXITCODE -ne 0) { throw "Production $Action failed with exit code $LASTEXITCODE. Keep the run evidence." }
