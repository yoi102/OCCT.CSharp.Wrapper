param([Parameter(Mandatory)][string]$RunDir)
. "$PSScriptRoot/Build.Common.ps1"
$root = Split-Path $PSScriptRoot
$runAbsolute = [IO.Path]::GetFullPath($RunDir)
New-Item -ItemType Directory -Force $runAbsolute | Out-Null
$marker = Join-Path $runAbsolute "must-not-exist-$([Guid]::NewGuid().ToString('N')).txt"
$hostExecutable = (Get-Process -Id $PID).Path
& $hostExecutable -NoProfile -File "$root/tests/BuildFailureProbe.ps1" -LogPath "$runAbsolute/expected-exit7.log" -MarkerPath $marker *> "$runAbsolute/expected-failure.log"
$code = $LASTEXITCODE
if ($code -eq 0 -or (Test-Path $marker)) { throw 'Failure propagation did not stop the downstream operation.' }
Save-Json @{ passed=$true; child_exit_code=$code; external_exit_code=7; downstream_executed=$false; evidence='expected-exit7.log' } "$runAbsolute/failure-propagation.json"
