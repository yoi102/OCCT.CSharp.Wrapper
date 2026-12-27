param([Parameter(Mandatory)][string]$RunDir)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
$output = "artifacts/regeneration/$(Split-Path $RunDir -Leaf)"
if (Test-Path $output) { throw 'Regeneration output must be a new directory.' }
& "$PSScriptRoot/Generate.ps1" -OutputRoot $output -RunDir "$RunDir/regeneration"
$compared = @()
foreach ($file in Get-ChildItem generated/bootstrap -File -Recurse) {
    $relative = [IO.Path]::GetRelativePath((Join-Path $root 'generated/bootstrap'), $file.FullName)
    $other = Join-Path $output $relative
    if (!(Test-Path $other)) { throw "Regenerated file is missing: $relative" }
    $firstHash = (Get-FileHash $file.FullName -Algorithm SHA256).Hash
    $secondHash = (Get-FileHash $other -Algorithm SHA256).Hash
    if ($firstHash -ne $secondHash) { throw "Regeneration changed content: $relative" }
    $compared += @{ path=$relative; sha256=$firstHash }
}
if (@(Get-ChildItem $output -File -Recurse).Count -ne $compared.Count) { throw 'Regeneration produced an unexpected file count.' }
Save-Json @{ passed=$true; normalization='none; byte-identical output required'; files=$compared; source_directory='generated/bootstrap'; second_directory=$output } "$RunDir/regeneration.json"
