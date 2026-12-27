Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
# Process scope only: SDK first use in an isolated CLI home must not edit user PATH.
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = '0'

function Initialize-Msvc {
    $originalPath = $env:PATH
    $cmakeBin = Split-Path (Get-Command cmake.exe).Source
    $vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    $vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
    if (!$vs) { throw 'MSVC x64 installation was not found.' }
    $vcvars = Join-Path $vs 'VC\Auxiliary\Build\vcvarsall.bat'
    $lines = & $env:ComSpec /d /c "`"$vcvars`" x64 -vcvars_ver=14.44 >nul && set"
    if ($LASTEXITCODE -ne 0) { throw "vcvarsall failed: $LASTEXITCODE" }
    foreach ($line in $lines) {
        if ($line -match '^([^=]+)=(.*)$') {
            [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
        }
    }
    $ninja = Join-Path $vs 'Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe'
    if (!(Test-Path $ninja)) { throw 'Ninja was not found in Visual Studio.' }
    $kits = "${env:ProgramFiles(x86)}\Windows Kits\10"
    $sdkVersion = '10.0.26100.0'
    foreach ($part in @('ucrt', 'shared', 'um', 'winrt')) {
        $includePath = Join-Path $kits "Include\$sdkVersion\$part"
        if (!(Test-Path $includePath)) { throw "Windows SDK include is missing: $includePath" }
        $env:INCLUDE += ";$includePath"
    }
    $env:LIB += ";$kits\Lib\$sdkVersion\ucrt\x64;$kits\Lib\$sdkVersion\um\x64"
    $sdkSupplement = Join-Path (Split-Path $PSScriptRoot) 'external\windows-sdk-cpp-x64\c\um\x64'
    if (Test-Path $sdkSupplement) { $env:LIB = "$sdkSupplement;$env:LIB" }
    $env:WindowsSdkDir = "$kits\"
    $env:WindowsSDKVersion = "$sdkVersion\"
    $env:PATH = "$cmakeBin;$(Split-Path $ninja);$kits\bin\$sdkVersion\x64;$env:PATH;$originalPath;${env:SystemRoot}\System32"
    # vcvars sets Platform=x64; do not let it alter SDK-style managed output paths.
    [Environment]::SetEnvironmentVariable('Platform', $null, 'Process')
    if (!(Get-Command cl.exe -ErrorAction SilentlyContinue)) { throw 'vcvarsall did not expose cl.exe.' }
    return $vs
}

function Invoke-Logged {
    param([string]$FilePath, [string[]]$Arguments, [string]$LogPath)
    New-Item -ItemType Directory -Force (Split-Path $LogPath) | Out-Null
    $start = [DateTimeOffset]::Now.ToString('o')
    "COMMAND: $FilePath $($Arguments -join ' ')`nSTART: $start`nCWD: $PWD" | Set-Content -Encoding utf8 $LogPath
    & $FilePath @Arguments 2>&1 | ForEach-Object { "$PSItem" } | Tee-Object -FilePath $LogPath -Append | Write-Host
    $code = $LASTEXITCODE
    "EXIT_CODE: $code`nEND: $([DateTimeOffset]::Now.ToString('o'))" | Add-Content -Encoding utf8 $LogPath
    Save-Json @{ command=$FilePath; arguments=$Arguments; working_directory="$PWD"; started_at=$start; finished_at=[DateTimeOffset]::Now.ToString('o'); exit_code=$code; log=$LogPath; status=$(if ($code -eq 0) {'passed'} else {'failed'}) } "$LogPath.command.json"
    if ($code -ne 0) { throw "Command failed with exit code $code; see $LogPath" }
}

function Save-Json {
    param($Value, [string]$Path)
    New-Item -ItemType Directory -Force (Split-Path $Path) | Out-Null
    $Value | ConvertTo-Json -Depth 16 | Set-Content -Encoding utf8 $Path
}

function Resolve-WorkspaceChildPath {
    param([string]$Path, [string]$Workspace = (Split-Path $PSScriptRoot))
    $workspacePath = [IO.Path]::GetFullPath($Workspace).TrimEnd('\', '/')
    $absolute = [IO.Path]::GetFullPath($Path, $workspacePath)
    if (!$absolute.StartsWith($workspacePath + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Path must be a child of the workspace: $Path"
    }
    # Refuse junctions/symlinks before any directory replacement or recursive move.
    $current = $absolute
    while ($current -and $current -ne $workspacePath) {
        if ((Test-Path -LiteralPath $current) -and ((Get-Item -LiteralPath $current).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Workspace path crosses a reparse point: $current"
        }
        $current = Split-Path $current
    }
    return $absolute
}

function Get-TreeHashes {
    param([string]$Path)
    @(Get-ChildItem -LiteralPath $Path -Recurse -File | Sort-Object FullName | ForEach-Object {
        [ordered]@{ path=[IO.Path]::GetRelativePath($Path, $_.FullName); sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash }
    })
}
