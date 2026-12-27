param([string]$LogPath, [string]$MarkerPath)
. "$PSScriptRoot/../tools/Build.Common.ps1"
Invoke-Logged $env:ComSpec @('/d', '/c', 'exit 7') $LogPath
'Unexpected downstream execution' | Set-Content $MarkerPath
