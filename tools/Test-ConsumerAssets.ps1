param([Parameter(Mandatory)][string]$Consumer, [Parameter(Mandatory)][string]$Feed, [Parameter(Mandatory)][string]$RunDir)
. "$PSScriptRoot/Build.Common.ps1"
$assets = Get-Content "$Consumer/obj/project.assets.json" -Raw | ConvertFrom-Json -AsHashtable
if (@($assets.libraries.Values | Where-Object type -ne 'package').Count -ne 0) { throw 'Consumer resolved a source project.' }
if ($assets.packageFolders.Count -ne 1 -or [IO.Path]::GetFullPath(@($assets.packageFolders.Keys)[0]).TrimEnd('\','/') -ne [IO.Path]::GetFullPath("$Consumer/packages")) { throw 'Unexpected package cache.' }
$expected = @{}; $packages = @()
Add-Type -AssemblyName System.IO.Compression.ZipFile
foreach ($file in Get-ChildItem -LiteralPath $Feed -Filter '*.nupkg') {
    $zip = [IO.Compression.ZipFile]::OpenRead($file.FullName)
    try {
        $reader = [IO.StreamReader]::new(($zip.Entries | Where-Object FullName -Like '*.nuspec' | Select-Object -First 1).Open())
        try { [xml]$nuspec = $reader.ReadToEnd() } finally { $reader.Dispose() }
        $id = $nuspec.SelectSingleNode('//*[local-name()="metadata"]/*[local-name()="id"]').InnerText
        $version = $nuspec.SelectSingleNode('//*[local-name()="metadata"]/*[local-name()="version"]').InnerText
        $key = "$id/$version"
        if (!$assets.libraries.ContainsKey($key)) { throw "Package not resolved: $key" }
        $cached = "$Consumer/packages/$($id.ToLowerInvariant())/$version/$($id.ToLowerInvariant()).$version.nupkg"
        $hash = (Get-FileHash -LiteralPath $file.FullName).Hash
        if ((Get-FileHash -LiteralPath $cached).Hash -ne $hash) { throw "Restored cache differs from current feed: $key" }
        $packages += @{ id=$id; version=$version; file=$file.FullName; sha256=$hash; restored_package=$cached }
        foreach ($entry in $zip.Entries | Where-Object FullName -Match '^(lib/net10.0|runtimes/win-x64/native)/[^/]+\.dll$') {
            $name = Split-Path $entry.FullName -Leaf
            if ($expected.ContainsKey($name)) { throw "Duplicate runtime asset: $name" }
            $stream = $entry.Open()
            try { $sha = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($stream)) } finally { $stream.Dispose() }
            $expected[$name] = @{ name=$name; package=$key; package_path=$entry.FullName; sha256=$sha; native=$entry.FullName.StartsWith('runtimes/') }
        }
    } finally { $zip.Dispose() }
}
if ($packages.Count -ne 2 -or $expected.Count -ne 6) { throw 'Unexpected P1 candidate asset set.' }
foreach ($pair in @(@{result='consumer-results.json'; directory="$Consumer/bin/Release/net10.0/win-x64"}, @{result='published-consumer-results.json'; directory="$Consumer/publish"})) {
    $result = Get-Content "$RunDir/$($pair.result)" -Raw | ConvertFrom-Json
    if (!$result.passed) { throw "Consumer failed: $($pair.result)" }
    $directory = [IO.Path]::GetFullPath($pair.directory)
    foreach ($asset in $expected.Values) {
        if ((Get-FileHash -LiteralPath "$directory/$($asset.name)").Hash -ne $asset.sha256) { throw "Output differs from package: $($asset.name)" }
    }
    $nativeAssets = @($expected.Values | Where-Object native)
    if ($result.modules.Count -ne $nativeAssets.Count) { throw 'Required native module was not observed.' }
    foreach ($module in $result.modules) {
        if ((Split-Path $module.FileName) -ne $directory -or !$expected.ContainsKey($module.ModuleName) -or $module.sha256 -ne $expected[$module.ModuleName].sha256) {
            throw "Native module loaded from an unexpected origin or content: $($module.FileName)"
        }
    }
}
Save-Json @{ passed=$true; feed=$Feed; packages=$packages; runtime_assets=@($expected.Values | Sort-Object name); assets_file="$Consumer/obj/project.assets.json"; assets_sha256=(Get-FileHash "$Consumer/obj/project.assets.json").Hash; no_project_reference=$true; output_and_loaded_module_hashes_verified=$true } "$RunDir/consumer-provenance.json"
Copy-Item "$Consumer/obj/project.assets.json" "$RunDir/consumer-project.assets.json"
