#requires -Version 5.1
[CmdletBinding()]
param([ValidateSet('local','clean_system')][string]$MachineRole = 'local', [string]$MachineDescription = '')
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$kit = $PSScriptRoot
$resultDirectory = Join-Path $kit ('results/' + [DateTimeOffset]::Now.ToString('yyyyMMdd-HHmmss') + '-' + [Guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Force $resultDirectory | Out-Null
function Write-Report($Value, [string]$Name) {
    $Value | ConvertTo-Json -Depth 16 | Set-Content -Encoding UTF8 (Join-Path $resultDirectory $Name)
}
$saved = @{}
$started = [DateTimeOffset]::Now.ToString('o')
try {
    if (![Environment]::Is64BitOperatingSystem -or ![Environment]::Is64BitProcess) { throw 'Use Windows x64 PowerShell.' }
    $manifest = Get-Content (Join-Path $kit 'kit-manifest.json') -Raw | ConvertFrom-Json
    foreach ($file in $manifest.files) {
        $path = [IO.Path]::GetFullPath((Join-Path $kit $file.path))
        if (!$path.StartsWith($kit.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Invalid manifest path.' }
        if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $file.sha256) { throw "Kit integrity failure: $($file.path)" }
    }
    $tools = @('swig.exe','cl.exe','cmake.exe','dotnet.exe') | ForEach-Object {
        $command = Get-Command $_ -ErrorAction SilentlyContinue | Select-Object -First 1
        @{ name=$_; path=$(if ($command) { $command.Source } else { $null }) }
    }
    $relatedNames = @(Get-ChildItem Env: | Where-Object Name -Match '^(CASROOT$|CSF_|OCCT_|SWIG_)' | ForEach-Object Name)
    $pathHasOcct = $env:PATH -match '(?i)(OCCT|Open.?Cascade|swig)'
    $vcRuntime = @('vcruntime140.dll','vcruntime140_1.dll','msvcp140.dll') | ForEach-Object {
        $path = Join-Path $env:SystemRoot "System32/$_"
        @{ name=$_; present=(Test-Path -LiteralPath $path); version=$(if (Test-Path -LiteralPath $path) { (Get-Item -LiteralPath $path).VersionInfo.FileVersion } else { $null }) }
    }
    Write-Report @{
        started_at=$started; source_run=$manifest.source_run; machine_role=$MachineRole; machine_description=$MachineDescription
        os=[Environment]::OSVersion.VersionString; process_architecture=$env:PROCESSOR_ARCHITECTURE; powershell="$($PSVersionTable.PSVersion)"
        tools_on_path=@($tools); related_environment_names=$relatedNames; path_mentions_occt_or_swig=$pathHasOcct
        vc_runtime=@($vcRuntime); dotnet_source='self-contained app/'; manifest_sha256=(Get-FileHash (Join-Path $kit 'kit-manifest.json')).Hash
        limitations=@('PATH inventory cannot prove no SDK is installed elsewhere. Describe the clean machine origin; review results before closing CONSUME-02.')
    } 'environment.json'
    if ($MachineRole -eq 'clean_system' -and (!$MachineDescription -or $relatedNames.Count -gt 0 -or $pathHasOcct -or @($tools | Where-Object { $_.name -in @('swig.exe','cl.exe','cmake.exe') -and $_.path }).Count -gt 0)) {
        throw 'Clean-system run requires a machine description and no detected OCCT/SWIG/build tools in its process environment.'
    }
    if (@($vcRuntime | Where-Object { !$_.present }).Count -gt 0) { throw 'VC++ x64 runtime is missing. Install the official runtime separately; no prerequisite is installed by this runner.' }
    $names = @('PATH','DOTNET_MULTILEVEL_LOOKUP') + @(Get-ChildItem Env: | Where-Object Name -Match '^(CASROOT$|CSF_|OCCT_|SWIG_|DOTNET_ROOT|DOTNET_ADDITIONAL_DEPS$|DOTNET_SHARED_STORE$|DOTNET_STARTUP_HOOKS$)' | ForEach-Object Name)
    foreach ($name in $names | Sort-Object -Unique) {
        $saved[$name] = [Environment]::GetEnvironmentVariable($name,'Process')
        [Environment]::SetEnvironmentVariable($name,$null,'Process')
    }
    $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
    $env:DOTNET_MULTILEVEL_LOOKUP = '0'
    $application = Join-Path $kit 'app/PackageConsumer.exe'
    $resultPath = Join-Path $resultDirectory 'foundation-results.json'
    Push-Location $env:TEMP
    try {
        & $application $resultPath 2>&1 | Out-File -Encoding UTF8 (Join-Path $resultDirectory 'consumer.log')
        $code = $LASTEXITCODE
    } finally { Pop-Location }
    Write-Report @{ command=$application; arguments=@($resultPath); working_directory=$env:TEMP; started_at=$started; finished_at=[DateTimeOffset]::Now.ToString('o'); exit_code=$code } 'command.json'
    if ($code -ne 0) { throw "Consumer failed with exit code $code. See consumer.log and foundation-results.json." }
    $result = Get-Content $resultPath -Raw | ConvertFrom-Json
    if (!$result.passed -or $result.checks -ne 26) { throw 'Foundation behavior checks failed or changed.' }
    $native = @($manifest.runtime_assets | Where-Object native)
    if ($result.modules.Count -ne $native.Count) { throw 'Native module set differs from candidate.' }
    foreach ($module in $result.modules) {
        $asset = @($native | Where-Object name -EQ $module.ModuleName)
        if ($asset.Count -ne 1 -or (Split-Path $module.FileName) -ne (Join-Path $kit 'app') -or $module.sha256 -ne $asset[0].sha256) { throw "Unexpected native module: $($module.FileName)" }
    }
    Write-Report @{ passed=$true; machine_role=$MachineRole; source_run=$manifest.source_run; checks=$result.checks; module_origins_verified=$true; clean_system_gate='requires_evidence_review; local role never qualifies'; finished_at=[DateTimeOffset]::Now.ToString('o') } 'acceptance-result.json'
    Write-Host "Checks passed. Evidence: $resultDirectory"
} catch {
    Write-Report @{ passed=$false; machine_role=$MachineRole; error="$($_.Exception.Message)"; finished_at=[DateTimeOffset]::Now.ToString('o') } 'acceptance-result.json'
    Write-Error $_ -ErrorAction Continue
    exit 1
} finally {
    foreach ($name in $saved.Keys) { [Environment]::SetEnvironmentVariable($name,$saved[$name],'Process') }
}
