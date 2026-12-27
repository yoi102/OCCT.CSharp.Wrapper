param([Parameter(Mandatory)][string]$RunDir, [Parameter(Mandatory)][string]$Feed)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
Set-Location $root
if (!$RunDir) { $RunDir = "reports/runs/$([DateTimeOffset]::Now.ToString('yyyyMMdd-HHmmss'))-consumer" }
$runAbsolute = [IO.Path]::GetFullPath($RunDir)
$consumer = Resolve-WorkspaceChildPath "artifacts/consumers/$(Split-Path $RunDir -Leaf)"
if (Test-Path -LiteralPath $consumer) { throw 'Choose a new consumer directory; reuse would hide stale assets.' }
New-Item -ItemType Directory -Force "$consumer/Shared",$runAbsolute | Out-Null
Copy-Item tests/PackageConsumer/PackageConsumer.csproj,tests/PackageConsumer/Program.cs $consumer
Copy-Item tests/Shared/FoundationChecks.cs "$consumer/Shared/"
# No repository props/targets or sources participate in this isolated consumer.
(Get-Content "$consumer/PackageConsumer.csproj" -Raw).Replace('<Compile Include="../Shared/FoundationChecks.cs" Link="FoundationChecks.cs" />', '') | Set-Content -Encoding utf8 "$consumer/PackageConsumer.csproj"
'<Project />' | Set-Content -Encoding utf8 "$consumer/Directory.Build.props"
'<Project />' | Set-Content -Encoding utf8 "$consumer/Directory.Build.targets"
$feed = Resolve-WorkspaceChildPath $Feed
$cache = "$consumer/packages"
@"
<configuration><config><add key="globalPackagesFolder" value="$cache" /></config><fallbackPackageFolders><clear /></fallbackPackageFolders><packageSources><clear /><add key="local" value="$feed" /><add key="nuget.org" value="https://api.nuget.org/v3/index.json" /></packageSources><packageSourceMapping><packageSource key="local"><package pattern="OCCT.Wrapper.*" /></packageSource><packageSource key="nuget.org"><package pattern="Microsoft.*" /></packageSource></packageSourceMapping></configuration>
"@ | Set-Content -Encoding utf8 "$consumer/NuGet.Config"
Invoke-Logged dotnet @('restore',"$consumer/PackageConsumer.csproj",'--packages',$cache,'--configfile',"$consumer/NuGet.Config") "$RunDir/consumer-restore.log"
$restoreProperties = @("-p:RestorePackagesPath=$cache","-p:RestoreConfigFile=$consumer/NuGet.Config",'-p:RestoreFallbackFolders=','-p:DisableImplicitNuGetFallbackFolder=true')
Invoke-Logged dotnet (@('build',"$consumer/PackageConsumer.csproj",'-c','Release','--no-restore') + $restoreProperties) "$RunDir/consumer-build.log"
Invoke-Logged dotnet (@('publish',"$consumer/PackageConsumer.csproj",'-c','Release','--self-contained','true','-o',"$consumer/publish") + $restoreProperties) "$RunDir/consumer-publish.log"
$saved = @{}
$environmentNames = @('PATH','DOTNET_MULTILEVEL_LOOKUP') + @(Get-ChildItem Env: | Where-Object Name -Match '^(CASROOT$|CSF_|OCCT_|SWIG_|DOTNET_ROOT|DOTNET_ADDITIONAL_DEPS$|DOTNET_SHARED_STORE$|DOTNET_STARTUP_HOOKS$)' | ForEach-Object Name)
foreach ($name in $environmentNames | Sort-Object -Unique) {
    $saved[$name] = [Environment]::GetEnvironmentVariable($name,'Process')
    [Environment]::SetEnvironmentVariable($name,$null,'Process')
}
try {
    $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
    $env:DOTNET_MULTILEVEL_LOOKUP = '0'
    Push-Location $env:TEMP
    try {
        Invoke-Logged (Join-Path $env:ProgramFiles 'dotnet/dotnet.exe') @("$consumer/bin/Release/net10.0/win-x64/PackageConsumer.dll","$runAbsolute/consumer-results.json") "$runAbsolute/consumer-run.log"
        Invoke-Logged "$consumer/publish/PackageConsumer.exe" @("$runAbsolute/published-consumer-results.json") "$runAbsolute/published-consumer-run.log"
    } finally { Pop-Location }
} finally {
    foreach ($name in $saved.Keys) { [Environment]::SetEnvironmentVariable($name,$saved[$name],'Process') }
}
& "$PSScriptRoot/Test-ConsumerAssets.ps1" -Consumer $consumer -Feed $feed -RunDir $RunDir
Save-Json @{ path=$consumer; feed=$feed; package_only=$true; clean_machine_verified=$false; sanitized_environment_names=@($saved.Keys); note='Both local execution modes use sanitized process environment; clean-system validation is deferred by user.' } "$RunDir/consumer-location.json"
