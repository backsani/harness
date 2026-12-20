# Saves the current changes of the debug copy as a patch, then returns it to the last commit (baseline or repro).
param([Parameter(Mandatory)][string]$BugDir, [Parameter(Mandatory)][ValidatePattern('^[A-Za-z0-9-]+$')][string]$Name)
. "$PSScriptRoot\common.ps1"
$s = Get-Session $BugDir
$dir = Join-Path ([IO.Path]::GetFullPath($BugDir)) 'experiments'
New-Item -ItemType Directory -Force $dir | Out-Null
$patch = Join-Path $dir "$Name.patch"
if (Test-Path -LiteralPath $patch) { $patch = Join-Path $dir "$Name-$(Get-Date -Format 'yyyyMMdd-HHmmss').patch" }
Invoke-CopyGit $s @('add', '-A') | Out-Null
Invoke-CopyGit $s @('diff', '--cached', '--binary', "--output=$patch") | Out-Null
Invoke-CopyGit $s @('reset', '-q', '--hard', 'HEAD') | Out-Null
Write-Host "RESTORED (changes saved to $patch)"
exit 0
