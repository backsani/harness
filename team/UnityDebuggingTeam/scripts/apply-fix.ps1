# Without -Apply: writes fix.patch and checks that the original project can take the fix.
# With -Apply: copies the fixed files to the original project. Run it only after the user approved the patch.
# Exit codes: 0 ok, 1 nothing to apply, 2 conflict with the original, 3 REFUSED
param([Parameter(Mandatory)][string]$BugDir, [switch]$Apply)
. "$PSScriptRoot\common.ps1"
$s = Get-Session $BugDir
$BugDir = [IO.Path]::GetFullPath($BugDir)
$gate = Join-Path $BugDir 'gate-verify.json'
if (-not (Test-Path -LiteralPath $gate) -or (Read-Json $gate).verdict -ne 'PASS') { Write-Host 'REFUSED: the Verify gate has not passed'; exit 3 }
$base = (Read-Json $gate).commit
$patch = Join-Path $BugDir 'fix.patch'
$shown = if (Test-Path -LiteralPath $patch) { (Get-FileHash -LiteralPath $patch).Hash }
$paths = @('--', '.', ":(exclude)$ReproDir", ':(exclude)Packages/packages-lock.json', ':(exclude)ProjectSettings/ProjectVersion.txt')
Invoke-CopyGit $s @('add', '-A') | Out-Null
Invoke-CopyGit $s (@('diff', '--cached', '--binary', '--no-renames', "--output=$patch", $base) + $paths) | Out-Null
$changes = @(Invoke-CopyGit $s (@('diff', '--cached', '--name-status', '--no-renames', $base) + $paths) | Where-Object { $_ })
if (-not $changes.Count) { Write-Host 'NO_CHANGES'; exit 1 }
if ($Apply -and $shown -ne (Get-FileHash -LiteralPath $patch).Hash) { Write-Host 'REFUSED: the fix changed after fix.patch was written. Review it again'; exit 3 }

$conflicts = @()
$items = foreach ($line in $changes) {
  $status, $rel = $line -split "`t", 2
  $target = Join-Path $s.project $rel
  if (-not (Test-Inside $target $s.project)) { throw "path outside the project: $rel" }
  $exists = Test-Path -LiteralPath $target
  if ($status -eq 'A') { if ($exists) { $conflicts += "$rel (already exists)" } }
  elseif (-not $exists) { $conflicts += "$rel (missing)" }
  else {
    $now = & git hash-object --no-filters -- $target
    if ($now -ne "$(Invoke-CopyGit $s @('rev-parse', "${base}:$rel"))") { $conflicts += "$rel (changed since the copy was made)" }
  }
  Write-Host "$status $rel"
  [pscustomobject]@{ Status = $status; Rel = $rel; Target = $target; Exists = $exists }
}
if ($conflicts.Count) { $conflicts | ForEach-Object { Write-Host "CONFLICT: $_" }; exit 2 }
if (-not $Apply) { Write-Host "READY: review $patch, then ask the user before using -Apply"; exit 0 }

foreach ($i in $items) {
  if ($i.Exists) {
    $backup = Join-Path $BugDir "backup\$($i.Rel)"
    New-Item -ItemType Directory -Force (Split-Path $backup) | Out-Null
    Copy-Item -LiteralPath $i.Target $backup
  }
  if ($i.Status -eq 'D') { Remove-Item -LiteralPath $i.Target }
  else {
    New-Item -ItemType Directory -Force (Split-Path $i.Target) | Out-Null
    Copy-Item -LiteralPath (Join-Path $s.copy $i.Rel) $i.Target -Force
  }
}
Write-Host "APPLIED $(@($items).Count) file(s). Previous versions: $BugDir\backup"
exit 0
