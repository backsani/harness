# First import and compile of the debug copy. Commits the result as "baseline".
# Exit codes: 0 ok, 1 compile error, 2 Unity failed or timed out
param([Parameter(Mandatory)][string]$BugDir, [int]$TimeoutSec = 3600)
. "$PSScriptRoot\common.ps1"
$s = Get-Session $BugDir
$runDir = Join-Path $BugDir 'runs\warmup'
New-Item -ItemType Directory -Force $runDir | Out-Null
$log = Join-Path $runDir 'unity.log'
$code = Invoke-Unity $s.unity "-batchmode -quit -projectPath `"$($s.copy)`" -logFile `"$log`"" $TimeoutSec
$errors = @(if (Test-Path -LiteralPath $log) { Select-String -LiteralPath $log -Pattern 'error CS\d+' | ForEach-Object { $_.Line } | Select-Object -Unique -First 10 })
if ($errors.Count) { Write-Host 'COMPILE_ERROR'; $errors | ForEach-Object { Write-Host $_ }; exit 1 }
if ($code -ne 0) { Write-Host "UNITY_FAILED: $code, see $log"; exit 2 }
Invoke-CopyGit $s @('add', '-A') | Out-Null
Invoke-CopyGit $s @('commit', '-q', '--allow-empty', '-m', 'baseline') | Out-Null
Write-Host 'WARMUP_OK'
exit 0
