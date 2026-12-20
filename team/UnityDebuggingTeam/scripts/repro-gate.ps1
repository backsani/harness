# Deterministic gate. Runs reproduction.ps1 exactly N times; every run must give the wanted exit code.
# reproduction.ps1 exit codes: 10 = bug reproduced, 0 = bug absent, other = infrastructure error
# Exit codes: 0 PASS, 1 FAIL, 2 INFRA_ERROR, 3 REFUSED (preconditions not met)
param(
  [Parameter(Mandatory)][string]$BugDir,
  [Parameter(Mandatory)][ValidateSet('Reproduce', 'Verify')][string]$Mode,
  [int]$Required = 3
)
. "$PSScriptRoot\common.ps1"
$s = Get-Session $BugDir
$BugDir = [IO.Path]::GetFullPath($BugDir)
$script = Join-Path $BugDir 'reproduction.ps1'
$outFile = Join-Path $BugDir "gate-$($Mode.ToLower()).json"
function Stop-Refused([string]$Message) { Write-Host "GATE $Mode REFUSED: $Message"; exit 3 }
if ($Required -lt 3) { Stop-Refused 'Required must be 3 or more' }
if (-not (Test-Path -LiteralPath $script)) { Stop-Refused 'reproduction.ps1 is missing' }
$sha = (Get-FileHash -LiteralPath $script -Algorithm SHA256).Hash
if (Test-Path -LiteralPath $outFile) { Remove-Item -LiteralPath $outFile }

if ($Mode -eq 'Reproduce') {
  # Before the fix only the repro test (and asmdef files the user approved) may differ from the baseline
  Invoke-CopyGit $s @('add', '-A') | Out-Null
  $extra = @(Invoke-CopyGit $s @('diff', '--cached', '--name-only') | Where-Object {
    $_ -and -not $_.StartsWith("$ReproDir/") -and $_ -notin 'Assets/Tests.meta', "$ReproDir.meta", 'Packages/packages-lock.json' -and $_ -notmatch '\.asmdef(\.meta)?$'
  })
  if ($extra.Count) { Stop-Refused "unexpected changes in the copy: $($extra -join ', ')" }
} else {
  $first = Join-Path $BugDir 'gate-reproduce.json'
  if (-not (Test-Path -LiteralPath $first)) { Stop-Refused 'the Reproduce gate has not passed' }
  $base = Read-Json $first
  if ($base.verdict -ne 'PASS') { Stop-Refused 'the Reproduce gate has not passed' }
  if ($base.reproSha256 -ne $sha) { Stop-Refused 'reproduction.ps1 changed after the Reproduce gate' }
  Invoke-CopyGit $s @('add', '-A') | Out-Null
  if (Invoke-CopyGit $s @('diff', '--cached', '--name-only', $base.commit, '--', $ReproDir)) { Stop-Refused 'the repro test changed after the Reproduce gate' }
}

$want = if ($Mode -eq 'Reproduce') { 10 } else { 0 }
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$codes = @()
for ($i = 1; $i -le $Required; $i++) {
  & powershell -NoProfile -ExecutionPolicy Bypass -File $script -RunId "$($Mode.ToLower())-$stamp-$i" | Out-Host
  $codes += $LASTEXITCODE
  if ($codes[-1] -ne $want) { break }
}
$hits = @($codes | Where-Object { $_ -eq $want }).Count
$infra = @($codes | Where-Object { $_ -notin 0, 10 }).Count
$verdict = if ($hits -eq $Required) { 'PASS' } elseif ($infra) { 'INFRA_ERROR' } else { 'FAIL' }
$commit = $null
if ($verdict -eq 'PASS' -and $Mode -eq 'Reproduce') {
  Invoke-CopyGit $s @('add', '-A') | Out-Null
  Invoke-CopyGit $s @('commit', '-q', '--allow-empty', '-m', 'repro') | Out-Null
  $commit = "$(Invoke-CopyGit $s @('rev-parse', 'HEAD'))"
} elseif ($Mode -eq 'Verify') { $commit = $base.commit }
Write-Json ([ordered]@{ mode = $Mode; verdict = $verdict; required = $Required; exitCodes = $codes; reproSha256 = $sha; commit = $commit; finishedAt = (Get-Date).ToString('o') }) $outFile
Write-Host "GATE $Mode $verdict [$($codes -join ',')]"
if ($verdict -eq 'PASS') { exit 0 } elseif ($verdict -eq 'FAIL') { exit 1 } else { exit 2 }
