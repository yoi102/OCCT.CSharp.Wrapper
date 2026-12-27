param([Parameter(Mandatory)][string]$RunDir)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
$lock = Get-Content versions/toolchain.lock.json -Raw | ConvertFrom-Json
Add-Type -AssemblyName System.IO.Compression.ZipFile
$verified = @()
foreach ($item in $lock.downloads) {
    if (!(Test-Path $item.archive)) {
        New-Item -ItemType Directory -Force (Split-Path $item.archive) | Out-Null
        $ProgressPreference = 'SilentlyContinue'
        Invoke-WebRequest $item.url -OutFile $item.archive
    }
    $hash = (Get-FileHash $item.archive -Algorithm SHA256).Hash
    if ($hash -ne $item.sha256) { throw "SHA256 mismatch for $($item.id); refusing extraction or build." }
    if (!(Test-Path $item.expected_path)) {
        New-Item -ItemType Directory -Force $item.destination | Out-Null
        if ($item.archive.EndsWith('.tar.gz')) {
            Invoke-Logged tar @('-xzf', $item.archive, '-C', $item.destination) "$RunDir/extract-$($item.id).log"
        } else {
            [IO.Compression.ZipFile]::ExtractToDirectory([IO.Path]::GetFullPath($item.archive), [IO.Path]::GetFullPath($item.destination), $true)
        }
    }
    if (!(Test-Path $item.expected_path)) { throw "Extracted input is incomplete: $($item.id)" }
    $verified += @{ id=$item.id; version=$item.version; url=$item.url; archive=$item.archive; sha256=$hash; verified=$true }
}
Save-Json @{ verified_at=[DateTimeOffset]::Now.ToString('o'); inputs=$verified } "$RunDir/verified-inputs.json"
