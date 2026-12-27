param([Parameter(Mandatory)][string]$RunDir)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
$null = Initialize-Msvc
$sdk = (& dotnet --version).Trim()
$cmake = (& cmake --version | Select-Object -First 1).Trim()
$ninja = (& ninja --version).Trim()
$swigPath = Join-Path $root 'external/swig-4.5.1-install/bin/swig.exe'
$swig = if (Test-Path $swigPath) { (& $swigPath -version | Out-String).Trim() } else { 'not_built' }
$pythonPath = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$python = if (Test-Path $pythonPath) { @{ path=$pythonPath; version=(& $pythonPath --version); required_for_build=$false } } else { @{ status='not_checked'; required_for_build=$false } }
$report = @{
    checked_at=[DateTimeOffset]::Now.ToString('o'); os=[Environment]::OSVersion.VersionString
    os_architecture=[Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString()
    process_architecture=[Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture.ToString()
    dotnet=@{ version=$sdk; path=(Get-Command dotnet).Source }
    cmake=@{ version=$cmake; path=(Get-Command cmake).Source }
    ninja=@{ version=$ninja; path=(Get-Command ninja).Source }
    compiler=@{ tools_version=$env:VCToolsVersion; path=(Get-Command cl.exe).Source }
    windows_sdk=@{ version=$env:WindowsSDKVersion; headers=$env:WindowsSdkDir; supplement='Microsoft.Windows.SDK.CPP.x64 10.0.26100.9169, hash locked' }
    swig=@{ version_output=$swig; path=$swigPath; source_build=$true; pcre=$false }
    git=@{ version=(& git --version); initialized=(Test-Path .git) }
    python=$python
    powershell=@{ version=$PSVersionTable.PSVersion.ToString(); path=(Get-Process -Id $PID).Path }
    disk_free_bytes=(Get-PSDrive C).Free
    note='PowerShell orchestrates generation/build; Python is optional for Word maintenance and is not a build dependency.'
}
if ($sdk -ne '10.0.402' -or $cmake -ne 'cmake version 4.4.2' -or $ninja -ne '1.13.2' -or $env:VCToolsVersion -ne '14.44.35207') {
    throw 'Tool versions differ from the frozen baseline. Inspect and record a lock migration before building.'
}
Save-Json $report "$RunDir/environment.json"
Save-Json $report 'reports/environment.json'
