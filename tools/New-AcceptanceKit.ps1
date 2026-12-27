param([Parameter(Mandatory)][string]$RunDir)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
$consumer = Get-Content "$RunDir/consumer-location.json" -Raw | ConvertFrom-Json
$provenance = Get-Content "$RunDir/consumer-provenance.json" -Raw | ConvertFrom-Json
if (!$provenance.passed) { throw 'Acceptance kit requires verified current package assets.' }
$kit = Resolve-WorkspaceChildPath "artifacts/acceptance/$(Split-Path $RunDir -Leaf)"
if (Test-Path -LiteralPath $kit) { throw 'Acceptance kit already exists.' }
New-Item -ItemType Directory "$kit/app","$kit/feed","$kit/licenses" | Out-Null
Copy-Item "$($consumer.path)/publish/*" "$kit/app" -Recurse
Copy-Item "$($consumer.feed)/*.nupkg" "$kit/feed"
Copy-Item packages/licenses/* "$kit/licenses"
Copy-Item tools/Run-Acceptance.ps1 "$kit/Run-Acceptance.ps1"
Copy-Item docs/acceptance-kit.md "$kit/README.md"
Save-Json @{
    schema_version=1; source_run=$RunDir; created_at=[DateTimeOffset]::Now.ToString('o')
    rid='win-x64'; framework='net10.0'; self_contained=$true
    clean_system_validation='deferred_by_user_not_run'
    prerequisites=@('Windows 10/11 x64','VC++ 2015-2022 x64 runtime compatible with MSVC 14.44; not bundled or auto-installed')
    runtime_assets=$provenance.runtime_assets
    packages=@($provenance.packages | ForEach-Object { @{id=$_.id; version=$_.version; sha256=$_.sha256} })
    files=@(Get-TreeHashes $kit)
} "$kit/kit-manifest.json"
$archive = "$kit.zip"
if (Test-Path -LiteralPath $archive) { throw 'Acceptance archive already exists.' }
Add-Type -AssemblyName System.IO.Compression.ZipFile
[IO.Compression.ZipFile]::CreateFromDirectory($kit,$archive)
Save-Json @{ prepared=$true; executed=$false; directory=$kit; archive=$archive; sha256=(Get-FileHash $archive).Hash; manifest_sha256=(Get-FileHash "$kit/kit-manifest.json").Hash; clean_system_validation='deferred_by_user_not_run'; reason='User requested no clean-system validation for now; kit preparation is not acceptance.' } "$RunDir/acceptance-kit.json"
