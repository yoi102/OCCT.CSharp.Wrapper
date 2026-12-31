#requires -Version 7.4
# Authored for later execution. Not invoked by build.ps1 or project builds.
param(
    [Parameter(Mandatory)][string]$RunDir,
    [Parameter(Mandatory, ParameterSetName='Build')][string]$Feed,
    [Parameter(Mandatory, ParameterSetName='Build')][string]$BuildRun,
    [Parameter(Mandatory, ParameterSetName='Merged')][string]$MergedCandidate,
    [Parameter(Mandatory)][string]$Python,
    [string]$Version = '8.0.1-preview.29',
    [ValidatePattern('^net(?:6|7|8|9|10|11)\.0$')][string]$Framework = 'net10.0',
    [string]$SdkVersion,
    [string]$Dotnet,
    [ValidateSet('win-x64')][string]$Rid = 'win-x64',
    [string]$WrongArchitectureBinary,
    # Signature-verified private targeting pack (tools/Prepare-TargetingPack.py)
    # for an incomplete SDK packs directory; process-scoped MSBuild property only.
    [string]$TargetingPackReceipt,
    [switch]$NoSweep,
    [ValidateRange(30,43200)][int]$TimeoutSeconds = 28800
)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
$matrix = Resolve-WorkspaceChildPath (Join-Path $RunDir 'consumer-matrix')
if (Test-Path -LiteralPath $matrix) { throw 'Consumer matrix output exists; use a new run directory.' }
$mergedRoot = $null
if ($MergedCandidate) {
    $mergedRoot = (Resolve-Path -LiteralPath $MergedCandidate).Path
    $sourceFeed = Join-Path $mergedRoot 'feed'
    $buildEvidence = Join-Path $mergedRoot "evidence/$Rid"
    $inputRoot = $mergedRoot
    $inspectionSource = @('--merged-candidate',$mergedRoot,'--rid',$Rid)
} else {
    $sourceFeed = (Resolve-Path -LiteralPath $Feed).Path
    $buildEvidence = (Resolve-Path -LiteralPath $BuildRun).Path
    $inputRoot = $buildEvidence
    $inspectionSource = @('--build-run',$buildEvidence,'--rid',$Rid)
}
foreach ($inputPath in @($inputRoot, $sourceFeed)) {
    $prefix = [IO.Path]::GetFullPath($inputPath).TrimEnd([IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
    if ($matrix.Equals($prefix.TrimEnd([IO.Path]::DirectorySeparatorChar), [StringComparison]::OrdinalIgnoreCase) -or
        $matrix.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) { throw 'Consumer output must be outside immutable candidate inputs.' }
}
$pythonExecutable = (Resolve-Path -LiteralPath $Python).Path
# The production environment intentionally does not inherit PATHEXT. PowerShell
# also uses it to classify fully qualified executables when invoking pipelines.
# Allow the .exe tools used here without inheriting shell/script associations.
$env:PATHEXT = '.EXE'
$dotnet = if ($Dotnet) { (Resolve-Path -LiteralPath $Dotnet).Path } else { (Get-Command dotnet.exe -CommandType Application).Source }
$effectiveSdkVersion = if ($SdkVersion) { $SdkVersion } else { (Get-Content -LiteralPath (Join-Path $root 'global.json') -Raw | ConvertFrom-Json).sdk.version }
$source = Join-Path $matrix 'source'
$localFeed = Join-Path $matrix 'feed'
$cache = Join-Path $matrix 'packages'
$foreign = Join-Path $matrix 'foreign-working-directory'
$null = New-Item -ItemType Directory -Path $source,$localFeed,$cache,$foreign -Force
$summaryPath = Join-Path $matrix 'matrix.json'
$summary = [ordered]@{
    status='running'; version=$Version; framework=$Framework; sdk_version=$effectiveSdkVersion; sweep_skipped=[bool]$NoSweep; rid=$Rid; clean_machine='not_run'; ci='not_run'
    source_feed=$sourceFeed; input_build_evidence=$buildEvidence; merged_candidate=$mergedRoot; local_feed=$localFeed; package_cache=$cache; cases=@(); packages=@(); asset_provenance=@(); runtime_member_evidence=@()
}
Save-Json $summary $summaryPath
if ($TargetingPackReceipt) {
    $receiptPath = (Resolve-Path -LiteralPath $TargetingPackReceipt).Path
    $sdkVersion = (Get-Content -LiteralPath (Join-Path $root 'global.json') -Raw | ConvertFrom-Json).sdk.version
    $verifier = "import json, sys; from pathlib import Path; sys.path.insert(0, sys.argv[4]); " +
        "from occtwrap.targeting_pack import verify; print(json.dumps(verify(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])))"
    $verified = & $pythonExecutable -B -c $verifier $receiptPath $dotnet $sdkVersion (Join-Path $root 'generator')
    if ($LASTEXITCODE -ne 0) { throw 'Private targeting pack verification failed.' }
    $summary.targeting_pack = ($verified | Out-String | ConvertFrom-Json)
    $env:NetCoreTargetingPackRoot = $summary.targeting_pack.packs_root
    Save-Json $summary $summaryPath
}

function Invoke-IsolatedConsumer([string]$Executable, [string[]]$Arguments, [string]$Name) {
    $start = [Diagnostics.ProcessStartInfo]::new()
    $start.FileName = $Executable
    $start.WorkingDirectory = $foreign
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    foreach ($argument in $Arguments) { $start.ArgumentList.Add($argument) }
    foreach ($key in @($start.Environment.Keys)) {
        if ($key -match '^(CSF_|CASROOT$|OCCT_|OpenCASCADE_)') { $null = $start.Environment.Remove($key) }
    }
    $start.Environment['PATH'] = "$env:SystemRoot\System32;$env:SystemRoot"
    $start.Environment['DOTNET_ROOT'] = Split-Path $dotnet
    $start.Environment['DOTNET_ADD_GLOBAL_TOOLS_TO_PATH'] = '0'
    $start.Environment['DOTNET_MULTILEVEL_LOOKUP'] = '0'
    $process = [Diagnostics.Process]::Start($start)
    $stdout = $process.StandardOutput.ReadToEndAsync()
    $stderr = $process.StandardError.ReadToEndAsync()
    $finished = $process.WaitForExit($TimeoutSeconds * 1000)
    if (!$finished) { $process.Kill($true); $process.WaitForExit() }
    $outPath = Join-Path $matrix "$Name.stdout.log"
    $errPath = Join-Path $matrix "$Name.stderr.log"
    [IO.File]::WriteAllText($outPath, $stdout.GetAwaiter().GetResult())
    [IO.File]::WriteAllText($errPath, $stderr.GetAwaiter().GetResult())
    $exitCode = $process.ExitCode
    $process.Dispose()
    $record = [ordered]@{name=$Name; executable=$Executable; arguments=$Arguments; cwd=$foreign; timeout=(!$finished); exit_code=$exitCode; stdout=$outPath; stderr=$errPath; status=$(if ($finished -and $exitCode -eq 0) {'passed'} else {'failed'})}
    $summary.cases += $record
    Save-Json $summary $summaryPath
    if (!$finished -or $exitCode -ne 0) { throw "Consumer failed: $Name; see $outPath and $errPath" }
}

# Exit code 0 alone is not enough: a native destructor run at process exit (Draw's Tcl_Exit(0)) can replace it.
function Assert-ConsumerResults([string]$Path, [string]$Name) {
    $reportDoc = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
    $expectedMajor = ($Framework -replace '^net(\d+)\.0$', '$1')
    if ($reportDoc.framework -notlike ".NET $expectedMajor.0*") {
        throw "Consumer $Name ran on unexpected runtime '$($reportDoc.framework)'; expected '.NET $expectedMajor.0*'."
    }
    $cases = @($reportDoc.results)
    $failedCases = @($cases | Where-Object { $_.status -ne 'passed' } | ForEach-Object { $_.name })
    if ($cases.Count -eq 0 -or $failedCases.Count -gt 0) {
        $record = $summary.cases | Where-Object { $_.name -eq $Name } | Select-Object -Last 1
        $record.status = 'failed'
        $record['failed_cases'] = $failedCases
        Save-Json $summary $summaryPath
        throw "Consumer cases failed in ${Name}: $($failedCases -join ', '); see $Path"
    }
}

try {
    $configuration = Get-Content -LiteralPath (Join-Path $buildEvidence 'production-config.json') -Raw | ConvertFrom-Json
    $build = Get-Content -LiteralPath (Join-Path $buildEvidence 'production-build.json') -Raw | ConvertFrom-Json
    if ($build.status -ne 'packed' -or $build.rid -ne $Rid) { throw 'A packed production run for the selected RID is required.' }
    if ($PSBoundParameters.ContainsKey('Version') -and $Version -ne $configuration.wrapper_version) { throw 'Requested version differs from candidate.' }
    $Version = $configuration.wrapper_version
    $summary.version = $Version
    if ($mergedRoot) {
        $mergedState = Get-Content -LiteralPath (Join-Path $mergedRoot 'multi-rid-candidate.json') -Raw | ConvertFrom-Json
        if ($mergedState.status -ne 'local_multi_rid_candidate' -or $Rid -notin $mergedState.rids) { throw 'Merged candidate does not contain this RID.' }
        foreach ($name in @('multi-rid-candidate.json','checksums.json')) {
            Copy-Item -LiteralPath (Join-Path $mergedRoot $name) -Destination (Join-Path $matrix "input-$name")
        }
    }
    $copiedEvidence = Join-Path $matrix 'build-evidence'
    $null = New-Item -ItemType Directory -Path $copiedEvidence
    foreach ($name in @('production-build.json','production-config.json','binding-plan.json','production-toolchain.lock.json','source-inputs.json')) {
        Copy-Item -LiteralPath (Join-Path $buildEvidence $name) -Destination (Join-Path $copiedEvidence $name)
    }
    # NuGet packages are the distribution unit (D165): a module names its
    # package with nuget_package, defaulting to its own name.
    $packageNames = [Collections.Generic.List[string]]::new()
    foreach ($module in $configuration.modules) {
        $packageName = $module.name
        if ($module.PSObject.Properties['nuget_package'] -and $module.nuget_package) { $packageName = $module.nuget_package }
        if (!$packageNames.Contains($packageName)) { $packageNames.Add($packageName) }
    }
    $packagePrefix = if ($configuration.PSObject.Properties['package_id_prefix'] -and $configuration.package_id_prefix) { [string]$configuration.package_id_prefix } else { 'OCCT.Wrapper' }
    $expectedFiles = @($packageNames | ForEach-Object { "$packagePrefix.$_.$Version.nupkg" })
    $feedFiles = @(Get-ChildItem -LiteralPath $sourceFeed -Filter '*.nupkg' -File | ForEach-Object Name)
    $unexpected = @($feedFiles | Where-Object { $_ -notin $expectedFiles })
    if ($unexpected.Count) { throw "Candidate feed has packages outside the configured package set: $($unexpected -join ', ')" }
    foreach ($fileName in $expectedFiles) {
        $package = Join-Path $sourceFeed $fileName
        if (!(Test-Path -LiteralPath $package -PathType Leaf)) { throw "Package missing from candidate feed: $fileName" }
        Copy-Item -LiteralPath $package -Destination (Join-Path $localFeed $fileName)
        $summary.packages += @{file=$fileName; sha256=(Get-FileHash -LiteralPath $package -Algorithm SHA256).Hash}
    }
    if ($SdkVersion) {
        Save-Json ([ordered]@{ sdk = [ordered]@{ version = $SdkVersion; rollForward = 'disable'; allowPrerelease = $false } }) (Join-Path $matrix 'global.json')
    } else {
        Copy-Item -LiteralPath (Join-Path $root 'global.json') -Destination (Join-Path $matrix 'global.json')
    }
    # Prevent an ancestor wrapper build configuration from importing source or
    # generated project assets into this independent PackageReference consumer.
    '<Project />' | Set-Content -LiteralPath (Join-Path $matrix 'Directory.Build.props') -Encoding utf8
    '<Project />' | Set-Content -LiteralPath (Join-Path $matrix 'Directory.Build.targets') -Encoding utf8
    Get-ChildItem -LiteralPath (Join-Path $root 'tests/Production.Consumer') -File |
        Where-Object { $_.Extension -in '.cs','.csproj' } |
        ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $source $_.Name) }
    # Common files are consumer-side orchestration, copied as ordinary .cs source.
    Get-ChildItem -LiteralPath (Join-Path $root 'samples/Common') -Filter '*.cs' -File |
        ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $source $_.Name) }
    $consumerInputs = @(Get-ChildItem -LiteralPath $source -File | Sort-Object Name | ForEach-Object {
        @{path=$_.Name; sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash}
    })
    Save-Json @{scope='copied consumer source before restore/build'; files=$consumerInputs} (Join-Path $matrix 'consumer-sources.json')
    # Source mapping pins every wrapper package to this run's copied feed.
    # Only the .NET SDK/runtime packs may come from the public NuGet source.
    $escapedFeed = [Security.SecurityElement]::Escape($localFeed)
    $nuget = Join-Path $matrix 'NuGet.Config'
    @"
<configuration>
  <fallbackPackageFolders><clear/></fallbackPackageFolders>
  <packageSources><clear/><add key="candidate" value="$escapedFeed"/><add key="dotnet" value="https://api.nuget.org/v3/index.json"/></packageSources>
  <packageSourceMapping>
    <clear/>
    <packageSource key="candidate"><package pattern="$packagePrefix.*"/></packageSource>
    <packageSource key="dotnet"><package pattern="Microsoft.NETCore.App.*"/><package pattern="Microsoft.AspNetCore.App.*"/><package pattern="Microsoft.WindowsDesktop.App.*"/></packageSource>
  </packageSourceMapping>
</configuration>
"@ | Set-Content -LiteralPath $nuget -Encoding utf8
    $project = Join-Path $source 'Production.Consumer.csproj'
    $previousLocation = Get-Location
    try {
        Set-Location $source
        foreach ($mode in @('framework-dependent','self-contained')) {
            $selfContained = if ($mode -eq 'self-contained') {'true'} else {'false'}
            $publish = Join-Path $matrix "中文 日本語 publish/$mode"
            $restoreArguments = @('restore',$project,'--configfile',$nuget,'--packages',$cache,'--no-http-cache','-r',$Rid,"-p:WrapperVersion=$Version","-p:WrapperPackagePrefix=$packagePrefix","-p:ConsumerTargetFramework=$Framework","-p:SelfContained=$selfContained",'-p:RestoreFallbackFolders=','-p:RestoreAdditionalProjectFallbackFolders=')
            if (Test-Path -LiteralPath (Join-Path $source 'packages.lock.json')) { $restoreArguments += '--locked-mode' }
            Invoke-Logged $dotnet $restoreArguments (Join-Path $matrix "$mode.restore.log")
            Copy-Item -LiteralPath (Join-Path $source 'obj/project.assets.json') -Destination (Join-Path $matrix "$mode.assets.json")
            Copy-Item -LiteralPath (Join-Path $source 'packages.lock.json') -Destination (Join-Path $matrix "$mode.packages.lock.json")
            Invoke-Logged $dotnet @('publish',$project,'--no-restore','-c','Release','-r',$Rid,'--self-contained',$selfContained,'-o',$publish,"-p:WrapperVersion=$Version","-p:WrapperPackagePrefix=$packagePrefix","-p:ConsumerTargetFramework=$Framework") (Join-Path $matrix "$mode.publish.log")
            if ((Get-FileHash -LiteralPath (Join-Path $source 'obj/project.assets.json')).Hash -ne (Get-FileHash -LiteralPath (Join-Path $matrix "$mode.assets.json")).Hash -or
                (Get-FileHash -LiteralPath (Join-Path $source 'packages.lock.json')).Hash -ne (Get-FileHash -LiteralPath (Join-Path $matrix "$mode.packages.lock.json")).Hash) {
                throw 'Publish changed the restored asset/lock inputs.'
            }
            $provenance = Join-Path $matrix "$mode.asset-provenance.json"
            $provenanceArguments = @((Join-Path $root 'tools/Inspect-ConsumerAssets.py')) + $inspectionSource + @('--framework',$Framework,'--feed',$localFeed,'--assets',(Join-Path $matrix "$mode.assets.json"),'--lock',(Join-Path $matrix "$mode.packages.lock.json"),'--cache',$cache,'--publish',$publish,'--project',$project,'--output',$provenance)
            Invoke-Logged $pythonExecutable $provenanceArguments (Join-Path $matrix "$mode.asset-provenance.log")
            $summary.asset_provenance += $provenance
            Save-Json $summary $summaryPath
            $application = Join-Path $publish 'Production.Consumer.exe'
            if ($mode -eq 'framework-dependent') {
                # Every case but the sweep, about a minute: proxies that nothing keeps alive are finalized while native code still uses them.
                $name = "$mode.collecting"
                Invoke-IsolatedConsumer $application @((Join-Path $matrix "$name.results.json"),(Join-Path $matrix "$name.work"),'--collect-continuously') $name
                Assert-ConsumerResults (Join-Path $matrix "$name.results.json") $name
            }
            $consumerArgs = @((Join-Path $matrix "$mode.results.json"),(Join-Path $matrix "$mode.work"))
            if ($NoSweep) { $consumerArgs += '--no-sweep' }
            Invoke-IsolatedConsumer $application $consumerArgs $mode
            Assert-ConsumerResults (Join-Path $matrix "$mode.results.json") $mode
            if (!$MergedCandidate) {
                $memberOutput = Join-Path $matrix "$mode.member-evidence"
                Invoke-Logged $pythonExecutable @((Join-Path $root 'tools/Attribute-RuntimeMembers.py'),'--build-run',$buildEvidence,'--consumer-report',(Join-Path $matrix "$mode.results.json"),'--loaded-report',(Join-Path $matrix "$mode.work/loaded-native-modules.json"),'--output',$memberOutput) (Join-Path $matrix "$mode.member-evidence.log")
                $summary.runtime_member_evidence += $memberOutput
                Save-Json $summary $summaryPath
            }
        }
    } finally { Set-Location $previousLocation }
    $positive = Join-Path $matrix '中文 日本語 publish/self-contained'
    $negativeCases = @('missing-bridge','mixed-version','wrong-rid-manifest','changed-file-hash','missing-resource','missing-dependency-manifest')
    if ($WrongArchitectureBinary) {
        $wrongBinary = (Resolve-Path -LiteralPath $WrongArchitectureBinary).Path
        $reader = [IO.BinaryReader]::new([IO.File]::OpenRead($wrongBinary))
        try {
            if ($reader.ReadUInt16() -ne 0x5a4d) { throw 'WrongArchitectureBinary must be an actual separately built PE DLL.' }
            $reader.BaseStream.Position = 0x3c
            $peOffset = $reader.ReadUInt32()
            $reader.BaseStream.Position = $peOffset
            if ($reader.ReadUInt32() -ne 0x4550) { throw 'Invalid wrong-architecture PE signature.' }
            $machine = $reader.ReadUInt16()
            if ($machine -notin 0x14c,0xaa64) { throw 'Provide an actual x86 or ARM64 DLL for the win-x64 negative case.' }
            $reader.BaseStream.Position = $peOffset + 22
            if (!($reader.ReadUInt16() -band 0x2000)) { throw 'Wrong-architecture fixture must be a DLL.' }
        } finally { $reader.Dispose() }
        $summary.wrong_architecture_input = @{path=$wrongBinary; machine=$machine; sha256=(Get-FileHash -LiteralPath $wrongBinary -Algorithm SHA256).Hash}
        $negativeCases += 'wrong-architecture-binary'
    } else {
        $summary.cases += @{name='wrong-architecture-binary'; status='not_run'; reason='Supply a separately built x86/ARM64 DLL via -WrongArchitectureBinary; a RID manifest edit is not equivalent.'}
    }
    foreach ($scenario in $negativeCases) {
        $negative = Resolve-WorkspaceChildPath (Join-Path $matrix "negative/$scenario")
        $null = New-Item -ItemType Directory -Path $negative -Force
        Get-ChildItem -LiteralPath $positive -Force | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $negative -Recurse }
        $manifestPath = Join-Path $negative 'occt/manifests/Foundation.json'
        if ($scenario -eq 'missing-resource') { $manifestPath = Join-Path $negative 'occt/manifests/OCAF.json' }
        $document = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
        $manifest = $document
        if ($document.schema_version -eq 2) { $manifest = $document.variants.$Rid }
        if ($null -eq $manifest -or $manifest.schema_version -ne 1 -or $manifest.rid -ne $Rid) { throw 'Missing or invalid selected deployment variant.' }
        $expectedType = 'InvalidOperationException'
        switch ($scenario) {
            'missing-bridge' {
                $bridge = $manifest.files | Where-Object kind -EQ 'bridge' | Select-Object -First 1
                $original = Resolve-WorkspaceChildPath (Join-Path $negative $bridge.runtime_path)
                $removed = Resolve-WorkspaceChildPath ($original + '.removed')
                Move-Item -LiteralPath $original -Destination $removed
                $expectedType = 'FileNotFoundException'; $fragment = $bridge.runtime_path
            }
            'mixed-version' { $manifest.version='0.0.0-mixed'; $fragment='Mixed or duplicate OCCT module' }
            'wrong-rid-manifest' { $manifest.rid='win-arm64'; $expectedType='BadImageFormatException'; $fragment='requires win-x64' }
            'changed-file-hash' { $manifest.files[0].sha256=('0' * 64); $fragment='differs from its package' }
            'missing-resource' { $manifest.resources[0].path='occt/nonexistent-resource'; $expectedType='DirectoryNotFoundException'; $fragment='nonexistent-resource' }
            'missing-dependency-manifest' {
                $dependencyManifest = Resolve-WorkspaceChildPath (Join-Path $negative 'occt/manifests/Topology.json')
                Move-Item -LiteralPath $dependencyManifest -Destination (Resolve-WorkspaceChildPath ($dependencyManifest + '.removed'))
                $fragment='requires missing deployment module'
            }
            'wrong-architecture-binary' {
                $bridge = $manifest.files | Where-Object kind -EQ 'bridge' | Select-Object -First 1
                $target = Resolve-WorkspaceChildPath (Join-Path $negative $bridge.runtime_path)
                Move-Item -LiteralPath $target -Destination (Resolve-WorkspaceChildPath ($target + '.original'))
                Copy-Item -LiteralPath $wrongBinary -Destination $target
                # Match the new file hash deliberately so the architecture check,
                # rather than the independent hash check, must reject this image.
                $bridge.sha256 = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash
                $expectedType='BadImageFormatException'; $fragment='actual architecture'
            }
        }
        Save-Json $document $manifestPath
        Invoke-IsolatedConsumer (Join-Path $negative 'Production.Consumer.exe') @('--expect-deployment-error',(Join-Path $matrix "$scenario.results.json"),$expectedType,$fragment) $scenario
    }
    $summary.status = if (!$WrongArchitectureBinary) { 'incomplete_wrong_architecture_not_run' } elseif ($NoSweep) { 'passed_local_tfm_matrix_no_sweep' } else { 'passed_local_matrix_only' }
    $summary.notes=@('Does not prove a clean machine, native leak freedom, CI or other platforms. Actual loaded module paths/hashes are in each positive work directory.')
} catch {
    $summary.status='failed'
    $summary.error=$_.Exception.ToString()
    throw
} finally { Save-Json $summary $summaryPath }
