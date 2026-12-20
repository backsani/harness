# Exit codes: 10 = this bug reproduced, 0 = correct behaviour, 20 = infrastructure error
param([string]$RunId = 'manual')
# --- Fill in per bug ---
$Platform   = 'PlayMode'      # EditMode or PlayMode
$TestFilter = 'BugRepro.'     # full test name; the test asserts the CORRECT behaviour
$Signature  = 'CHANGE_ME'     # regex that identifies this bug's failure message or stack trace
$TimeoutSec = 900
# -----------------------
$s = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'session.json'), [Text.Encoding]::UTF8) | ConvertFrom-Json
$out = Join-Path $PSScriptRoot "runs\$RunId"
New-Item -ItemType Directory -Force $out | Out-Null
$xml = Join-Path $out 'results.xml'
$log = Join-Path $out 'unity.log'
if (Test-Path -LiteralPath $xml) { Remove-Item -LiteralPath $xml }
if ($Signature -eq 'CHANGE_ME') { Write-Host 'INFRA: set $Signature first'; exit 20 }

# Do not add -quit: it can end the Editor before the tests finish
$unityArgs = "-batchmode -projectPath `"$($s.copy)`" -runTests -testPlatform $Platform " +
  "-testFilter `"$TestFilter`" -testResults `"$xml`" -logFile `"$log`""
$p = Start-Process -FilePath $s.unity -ArgumentList $unityArgs -PassThru -WindowStyle Hidden
if (-not $p.WaitForExit($TimeoutSec * 1000)) { & taskkill /PID $p.Id /T /F | Out-Null; Write-Host 'INFRA: timeout'; exit 20 }

if (-not (Test-Path -LiteralPath $xml)) { Write-Host "INFRA: no test results (compile error, licence or project lock?) see $log"; exit 20 }
$doc = New-Object System.Xml.XmlDocument
$doc.Load($xml)
$cases = @($doc.SelectNodes('//test-case'))
if ($cases.Count -eq 0) { Write-Host 'INFRA: filter matched no tests'; exit 20 }
$failed = @($cases | Where-Object { $_.result -eq 'Failed' })
if ($failed.Count -eq 0) {
  if (@($cases | Where-Object { $_.result -ne 'Passed' }).Count) { Write-Host 'INFRA: skipped or inconclusive test'; exit 20 }
  Write-Host 'NOT REPRODUCED'; exit 0
}
$other = @($failed | Where-Object { $_.InnerText -notmatch $Signature })
if ($other.Count) { Write-Host "INFRA: failed for a different reason: $($other[0].fullname)"; exit 20 }
Write-Host 'REPRODUCED'; exit 10
