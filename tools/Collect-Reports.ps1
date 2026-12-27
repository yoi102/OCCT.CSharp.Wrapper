param([Parameter(Mandatory)][string]$RunDir, [Parameter(Mandatory)][string]$Feed)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
$null = Initialize-Msvc
$lock = Get-Content versions/toolchain.lock.json -Raw | ConvertFrom-Json
$moduleConfig = Get-Content generator/config/modules.json -Raw | ConvertFrom-Json
$typeOwners = Get-Content generator/config/type-owners.json -Raw | ConvertFrom-Json -AsHashtable
$toolkitOwners = Get-Content generator/config/toolkit-owners.json -Raw | ConvertFrom-Json -AsHashtable
$surface = Get-Content generator/config/api-surface.json -Raw | ConvertFrom-Json -AsHashtable
$nativeRoot = 'artifacts/win-x64/Release/native-build/bin'
$installRoot = 'artifacts/win-x64/Release/occt-install'
$sourceRoot = 'external/OCCT-b8f597c677811d1f9f4d8a97f5ae2825c0353a42'
$nativeFiles = @(
    @{ name='OCCT.Wrapper.Foundation.Native.dll'; path="$nativeRoot/OCCT.Wrapper.Foundation.Native.dll"; owner='Foundation' },
    @{ name='OCCT.Wrapper.InteropProbe.Native.dll'; path="$nativeRoot/OCCT.Wrapper.InteropProbe.Native.dll"; owner='InteropProbe' }
)
foreach ($name in $toolkitOwners.owners.Keys) {
    $nativeFiles += @{ name=$name; path="$installRoot/bin/$name"; owner=$toolkitOwners.owners[$name] }
}
$metadata = foreach ($path in $toolkitOwners.source_metadata) {
    if (!(Test-Path "$sourceRoot/$path")) { throw "Missing toolkit source metadata: $path" }
    @{ path=$path; sha256=(Get-FileHash "$sourceRoot/$path" -Algorithm SHA256).Hash; content=(Get-Content "$sourceRoot/$path" -Raw) }
}
$occtFlags = Get-Content artifacts/win-x64/Release/occt-build/build.ninja -Raw
if ($occtFlags -notmatch 'FLAGS = [^\r\n]*[-/]MD\b' -or $occtFlags -notmatch 'FLAGS = [^\r\n]*/O2\b') {
    throw 'OCCT Release flags must include dynamic CRT and optimization.'
}
foreach ($file in $nativeFiles) {
    $file.sha256 = (Get-FileHash $file.path -Algorithm SHA256).Hash
    Invoke-Logged dumpbin @('/dependents', $file.path) "$RunDir/dependencies/$($file.name).log"
    Invoke-Logged dumpbin @('/headers', $file.path) "$RunDir/headers/$($file.name).log"
    $file.dependencies = @([regex]::Matches((Get-Content "$RunDir/dependencies/$($file.name).log" -Raw), '(?im)^\s+([A-Za-z0-9_.-]+\.dll)\s*$') | ForEach-Object {$_.Groups[1].Value} | Sort-Object -Unique)
    if ((Get-Content "$RunDir/headers/$($file.name).log" -Raw) -notmatch '8664 machine') { throw "Not x64: $($file.name)" }
}
foreach ($file in $nativeFiles) {
    foreach ($dependency in $file.dependencies) {
        if ($dependency -in @($nativeFiles | ForEach-Object {$_.name})) { continue }
        if ($dependency -match '^(VCRUNTIME|MSVCP|api-ms-|ext-ms-)') { continue }
        if (!(Test-Path "$env:SystemRoot/System32/$dependency")) { throw "Unresolved native dependency: $($file.name) -> $dependency" }
    }
}
$nativeReport = @{ rid='win-x64'; configuration='Release'; files=$nativeFiles; source_metadata=@($metadata); resources=@(); crt='MultiThreadedDLL'; prerequisites=@('Windows 11/10 x64', 'VC++ 2015-2022 x64 Redistributable compatible with MSVC 14.44'); evidence_run=$RunDir }
Save-Json $nativeReport 'reports/native-manifest.json'

$packages = @(); $ownersSeen = @{}
Add-Type -AssemblyName System.IO.Compression.ZipFile
foreach ($path in Get-ChildItem -LiteralPath $Feed -Filter '*.nupkg') {
    $zip = [IO.Compression.ZipFile]::OpenRead($path.FullName)
    try {
        $nuspecEntry = $zip.Entries | Where-Object FullName -Like '*.nuspec' | Select-Object -First 1
        $reader = [IO.StreamReader]::new($nuspecEntry.Open())
        try { [xml]$nuspec = $reader.ReadToEnd() } finally { $reader.Dispose() }
        $packageId = $nuspec.SelectSingleNode('//*[local-name()="metadata"]/*[local-name()="id"]').InnerText
        $packageVersion = $nuspec.SelectSingleNode('//*[local-name()="metadata"]/*[local-name()="version"]').InnerText
        foreach ($dep in $nuspec.SelectNodes('//*[local-name()="dependency"]')) {
            if ($dep.id -like 'OCCT.Wrapper.*' -and $dep.version -ne "[$packageVersion]") { throw "Unpinned package dependency in $packageId" }
        }
        $entries = @()
        foreach ($entry in $zip.Entries) {
            if ($entry.FullName.EndsWith('/')) { continue }
            $stream = $entry.Open()
            try { $hash = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($stream)) } finally { $stream.Dispose() }
            $entries += @{ path=$entry.FullName; size=$entry.Length; sha256=$hash }
            if ($entry.FullName -like 'runtimes/*/native/*.dll') {
                $name = Split-Path $entry.FullName -Leaf
                if ($ownersSeen.ContainsKey($name)) { throw "Duplicate native owner: $name" }
                $expected = $nativeFiles | Where-Object name -eq $name
                if (!$expected -or "OCCT.Wrapper.$($expected.owner)" -ne $packageId -or $expected.sha256 -ne $hash) { throw "Wrong native owner/content: $name" }
                $ownersSeen[$name] = $packageId
            }
        }
        $packages += @{ id=$packageId; version=$packageVersion; file=$path.FullName; sha256=(Get-FileHash $path.FullName).Hash; files=$entries }
    } finally { $zip.Dispose() }
}
if ($ownersSeen.Count -ne $nativeFiles.Count) { throw 'A required native artifact is missing from the package set.' }
Save-Json @{ packages=$packages; unique_native_owners=$ownersSeen; evidence_run=$RunDir } 'reports/package-contents.json'

$runtime = Get-Content "$RunDir/foundation-results.json" -Raw | ConvertFrom-Json
$consumer = Get-Content "$RunDir/consumer-results.json" -Raw | ConvertFrom-Json
$published = Get-Content "$RunDir/published-consumer-results.json" -Raw | ConvertFrom-Json
if (!$runtime.passed -or !$consumer.passed -or !$published.passed) { throw 'Runtime tests did not pass.' }
foreach ($required in @('consumer-provenance.json','generation-safety/generation-safety.json','regeneration.json')) {
    if (!(Get-Content "$RunDir/$required" -Raw | ConvertFrom-Json).passed) { throw "Required local validation failed: $required" }
}
$kit = Get-Content "$RunDir/acceptance-kit.json" -Raw | ConvertFrom-Json
if (!$kit.prepared -or $kit.executed -or (Get-FileHash $kit.archive).Hash -ne $kit.sha256) { throw 'Acceptance kit preparation state is inconsistent.' }
$methods = @()
foreach ($className in $surface.classes.Keys) {
    if (!$typeOwners.owners.ContainsKey($className) -or $typeOwners.owners[$className] -ne 'Foundation') { throw "Wrong type owner: $className" }
    $copies = @(Get-ChildItem generated/bootstrap/csharp -Recurse -Filter "$className.cs")
    if ($copies.Count -ne 1) { throw "Duplicate or missing generated type: $className" }
    foreach ($member in $surface.classes[$className].members) {
        $check = $runtime.results | Where-Object name -eq $member.check
        if (!$check -or !$check.passed) { throw "Missing behavioral evidence: $className::$($member.signature)" }
        $methods += @{ type=$className; signature=$member.signature; test=$member.check; owner='Foundation'; status='runtime_tested' }
    }
}
Save-Json @{ scope='P1 curated subset'; definition=$surface.definition; full_occt_denominator=$null; candidate_classes=2; generated_classes=2; native_compiled_classes=2; managed_compiled_classes=2; runtime_tested_classes=2; candidate_methods=$methods.Count; generated_methods=$methods.Count; native_compiled_methods=$methods.Count; managed_compiled_methods=$methods.Count; runtime_tested_methods=$methods.Count; methods=$methods; api_support_percentage_of_occt=$null; evidence_run=$RunDir } 'reports/coverage.json'
Save-Json @{ nodes=@($moduleConfig.modules | ForEach-Object { @{ name=$_.name; production=$_.production; depends_on=$_.depends_on } }); type_owners=$typeOwners.owners; native_owners=$ownersSeen; note='InteropProbe is a test-only package; Foundation has no managed Wrapper dependency.'; evidence_run=$RunDir } 'reports/dependency-graph.json'

$inputPaths = @('global.json','Directory.Build.props','Directory.Build.targets','CMakeLists.txt','CMakePresets.json','versions/toolchain.lock.json','build.ps1','docs/acceptance-kit.md')
foreach ($directory in @('generator','native','managed','tests','samples','tools')) {
    $inputPaths += Get-ChildItem $directory -Recurse -File | Where-Object { $_.FullName -notmatch '[\\/](bin|obj)[\\/]' -and $_.Extension -in @('.cs','.csproj','.i','.json','.cxx','.hxx','.ps1','.nuspec') } | ForEach-Object {[IO.Path]::GetRelativePath($root,$_.FullName)}
}
$inputs = @($inputPaths | Sort-Object -Unique | ForEach-Object { @{ path=$_; sha256=(Get-FileHash $_ -Algorithm SHA256).Hash } })
$inputText = ($inputs | ForEach-Object { "$($_.path)=$($_.sha256)" }) -join "`n"
$fingerprint = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($inputText)))
Save-Json @{ created_at=[DateTimeOffset]::Now.ToString('o'); rid='win-x64'; configuration='Release'; lock=$lock; input_fingerprint=$fingerprint; inputs=$inputs; native_artifacts=$nativeFiles; package_feed=$Feed; acceptance_kit=$kit; tests=@{ unique_scenarios=$runtime.checks; project=$runtime.checks; package_consumer=$consumer.checks; self_contained_publish=$published.checks }; clean_system_validation='deferred_by_user_not_run'; public_release='not_run'; evidence_run=$RunDir } 'reports/build-manifest.json'
foreach ($name in @('build-manifest','native-manifest','package-contents','coverage','dependency-graph')) {
    Copy-Item "reports/$name.json" "$RunDir/$name.json"
}
$commandRecords = @(Get-ChildItem $RunDir -Recurse -Filter '*.command.json' | ForEach-Object {Get-Content $_.FullName -Raw | ConvertFrom-Json})
$checks = @()
$evidenceById = [ordered]@{
    'ENV-01'=@('environment.json'); 'INPUT-01'=@('verified-inputs.json'); 'BUILD-01'=@('failure-propagation/failure-propagation.json')
    'NATIVE-01'=@('occt-build.log','occt-install.log'); 'LOAD-01'=@('p0-probe.log'); 'SWIG-01'=@('swig-Foundation.log','swig-InteropProbe.log')
    'COMPILE-01'=@('native-build.log','managed-build.log'); 'GP-01'=@('foundation-results.json'); 'LIFE-01'=@('foundation-results.json')
    'LIFE-02'=@('foundation-results.json'); 'EXC-01'=@('foundation-results.json'); 'MODULE-01'=@('foundation-results.json')
    'PACK-01'=@('pack-foundation.log','pack-probe.log'); 'CONSUME-01'=@('consumer-results.json','published-consumer-results.json'); 'REGEN-01'=@('regeneration.json')
    'GEN-SAFETY-01'=@('generation-safety/generation-safety.json'); 'PROVENANCE-01'=@('consumer-provenance.json')
}
foreach ($checkId in $evidenceById.Keys) {
    foreach ($path in $evidenceById[$checkId]) { if (!(Test-Path "$RunDir/$path")) { throw "Missing check evidence: $checkId / $path" } }
    $checks += @{ id=$checkId; status='passed'; evidence=$evidenceById[$checkId] }
}
$checks += @{ id='CONSUME-02'; status='not_run'; disposition='deferred_by_user'; evidence=@(); reason='User answered 不用验证先 to the clean-system validation question. No external clean-system run was attempted; Windows Sandbox remains prohibited.' }
Save-Json @{ run_id=(Split-Path $RunDir -Leaf); rid='win-x64'; configuration='Release'; input_fingerprint=$fingerprint; commands=$commandRecords; checks=$checks; acceptance_kit=$kit; strict_p0_gate='passed'; strict_p1_gate='not_passed'; public_release='not_run'; limitations=@('VC++ x64 runtime is an application prerequisite.','No full OCCT coverage, P2 Handle/Shape, other platforms or UI validation.','Controlled child exit-7 and SWIG missing-include failures are expected negative checks, not product failures.','Offline kit is prepared but not executed; clean-system validation is deferred by user.') } "$RunDir/run.json"
Write-Host "Reports collected. Local tests: $($runtime.checks) + $($consumer.checks). Strict P1 gate still requires clean-system validation."
