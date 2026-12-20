# Runs the project's own tests (the repro test is left out of the result).
# Exit codes: 0 no new failure, 1 new failure or missing test, 2 infrastructure error
param(
  [Parameter(Mandatory)][string]$BugDir,
  [Parameter(Mandatory)][ValidateSet('EditMode', 'PlayMode')][string]$Platform,
  [Parameter(Mandatory)][ValidatePattern('^[a-z0-9-]+$')][string]$Label,
  [string]$CompareTo,
  [int]$TimeoutSec = 900
)
. "$PSScriptRoot\common.ps1"
$s = Get-Session $BugDir
$runDir = Join-Path $BugDir "runs\tests-$Label-$Platform"
New-Item -ItemType Directory -Force $runDir | Out-Null
$xml = Join-Path $runDir 'results.xml'; $log = Join-Path $runDir 'unity.log'
if (Test-Path -LiteralPath $xml) { Remove-Item -LiteralPath $xml }
$code = Invoke-Unity $s.unity "-batchmode -projectPath `"$($s.copy)`" -runTests -testPlatform $Platform -testResults `"$xml`" -logFile `"$log`"" $TimeoutSec
if (-not (Test-Path -LiteralPath $xml)) { Write-Host "TESTS INFRA_ERROR: $code, see $log"; exit 2 }
$doc = New-Object System.Xml.XmlDocument; $doc.Load($xml)
$result = [ordered]@{}
foreach ($c in $doc.SelectNodes('//test-case')) { if ($c.fullname -notlike 'BugRepro.*') { $result[$c.fullname] = $c.result } }
Write-Json $result (Join-Path $runDir 'summary.json')
$failed = @($result.Keys | Where-Object { $result[$_] -eq 'Failed' })
Write-Host "TESTS $Platform total=$($result.Count) failed=$($failed.Count)"
$bad = $failed
if ($CompareTo) {
  $old = Read-Json (Join-Path $BugDir "runs\tests-$CompareTo-$Platform\summary.json")
  $bad = @($failed | Where-Object { $old.$_ -ne 'Failed' }) + @($old.PSObject.Properties.Name | Where-Object { $_ -and $old.$_ -eq 'Passed' -and $result[$_] -notin 'Passed', 'Failed' })
}
$bad | ForEach-Object { Write-Host "PROBLEM: $_" }
if ($bad.Count) { exit 1 } else { exit 0 }
