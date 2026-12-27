param([string]$OutputRoot = 'generated/bootstrap', [string]$RunDir, [string]$ConfigPath = 'generator/config/modules.json')
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
if (!$RunDir) { $RunDir = "reports/runs/$([DateTimeOffset]::Now.ToString('yyyyMMdd-HHmmss'))-generate" }
$swig = Join-Path $root 'external/swig-4.5.1-install/bin/swig.exe'
$destination = Resolve-WorkspaceChildPath $OutputRoot
$relative = [IO.Path]::GetRelativePath($root, $destination).Replace('\', '/')
if ($relative -ne 'generated/bootstrap' -and $relative -notlike 'artifacts/*/*') {
    throw 'Generation output must be generated/bootstrap or a nested directory under artifacts.'
}
$configFile = Resolve-WorkspaceChildPath $ConfigPath
$config = Get-Content -LiteralPath $configFile -Raw | ConvertFrom-Json
$seen = @{}
if (@($config.modules).Count -eq 0) { throw 'No modules configured.' }
foreach ($entry in $config.modules) {
    if ($entry.name -notmatch '^[A-Za-z][A-Za-z0-9_]*$' -or $seen.ContainsKey($entry.name)) { throw "Invalid or duplicate module: $($entry.name)" }
    if ($entry.namespace -notmatch '^[A-Za-z_][A-Za-z0-9_.]*$' -or $entry.bridge -notmatch '^[A-Za-z][A-Za-z0-9_.]*$') { throw 'Invalid namespace or bridge.' }
    foreach ($dependency in $entry.depends_on) {
        if (!$seen.ContainsKey($dependency)) { throw "Dependency must precede module $($entry.name): $dependency" }
    }
    $null = Get-Item -LiteralPath (Resolve-WorkspaceChildPath $entry.interface)
    $seen[$entry.name] = $true
}
$transaction = [Guid]::NewGuid().ToString('N')
$stage = Resolve-WorkspaceChildPath "artifacts/generation/stage-$transaction"
$backup = Resolve-WorkspaceChildPath "artifacts/generation/previous-$transaction"
New-Item -ItemType Directory -Force $stage,$RunDir | Out-Null
$oldSwigLib = $env:SWIG_LIB
$published = $false
try {
    $env:SWIG_LIB = Join-Path $root 'external/swig-4.5.1-install/bin/Lib'
    foreach ($entry in $config.modules) {
        $module = $entry.name
        $cs = "$stage/csharp/$module"
        $cpp = "$stage/cpp/$module"
        New-Item -ItemType Directory -Force $cs,$cpp | Out-Null
        Invoke-Logged $swig @('-c++', '-csharp', '-Igenerator/interfaces', '-Inative/adapters', '-namespace', $entry.namespace,
            '-dllimport', $entry.bridge, '-outdir', $cs, '-o', "$cpp/$($module)_wrap.cxx", $entry.interface) "$RunDir/swig-$module.log"
        if (@(Get-ChildItem $cs -Filter '*.cs').Count -eq 0 -or !(Test-Path "$cpp/$($module)_wrap.cxx")) { throw "Incomplete generation: $module" }
    }
    $files = @(Get-TreeHashes $stage)
    $inputs = @($configFile) + @(Get-ChildItem generator/interfaces,native/adapters -Recurse -File | ForEach-Object FullName) + @($config.modules | ForEach-Object { Resolve-WorkspaceChildPath $_.interface })
    $inputHashes = @($inputs | Sort-Object -Unique | ForEach-Object { @{ path=[IO.Path]::GetRelativePath($root,$_); sha256=(Get-FileHash -LiteralPath $_).Hash } })
    # Publish only a completely generated tree. Old output is retained for diagnosis.
    if (Test-Path -LiteralPath $destination) { Move-Item -LiteralPath $destination -Destination $backup }
    try {
        New-Item -ItemType Directory -Force (Split-Path $destination) | Out-Null
        Move-Item -LiteralPath $stage -Destination $destination
    } catch {
        if (Test-Path -LiteralPath $backup) { Move-Item -LiteralPath $backup -Destination $destination }
        throw
    }
    $published = $true
    Save-Json @{ passed=$true; output=$destination; previous_output=$backup; files=$files; inputs=$inputHashes; swig_sha256=(Get-FileHash $swig).Hash } "$RunDir/generation.json"
} catch {
    Save-Json @{ passed=$false; output=$destination; staging=$stage; active_output_replaced=$published; error="$($_.Exception.Message)" } "$RunDir/generation-failure.json"
    throw
} finally { $env:SWIG_LIB = $oldSwigLib }
