# Shared helpers. Dot-source from the other scripts. Keep this file ASCII (Windows PowerShell 5.1).
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$ReproDir = 'Assets/Tests/BugRepro'

function Get-DebugRoot {
  $root = if ($env:UNITY_DEBUG_ROOT) { $env:UNITY_DEBUG_ROOT } else { Join-Path $env:USERPROFILE 'UnityDebug' }
  [IO.Path]::GetFullPath($root).TrimEnd('\')
}

function Test-Inside([string]$Path, [string]$Parent) {
  [IO.Path]::GetFullPath($Path).StartsWith([IO.Path]::GetFullPath($Parent).TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)
}

function Write-Json($Object, [string]$Path) {
  [IO.File]::WriteAllText($Path, ($Object | ConvertTo-Json -Depth 6), (New-Object System.Text.UTF8Encoding $false))
}

function Read-Json([string]$Path) {
  [IO.File]::ReadAllText($Path, [Text.Encoding]::UTF8) | ConvertFrom-Json
}

function Get-Session([string]$BugDir) {
  $file = Join-Path $BugDir 'session.json'
  if (-not (Test-Path -LiteralPath $file)) { throw "session.json not found in $BugDir" }
  $s = Read-Json $file
  # Every script that changes files relies on this check: only copies below the debug root are touched.
  if (-not (Test-Inside $s.copy (Get-DebugRoot))) { throw "copy is outside the debug root: $($s.copy)" }
  if (-not (Test-Path -LiteralPath (Join-Path $s.copy '.git'))) { throw "debug copy is missing: $($s.copy)" }
  $s
}

# Runs git inside the debug copy only. Throws on failure and returns stdout lines.
function Invoke-CopyGit($Session, [string[]]$GitArgs) {
  $out = & git -C $Session.copy -c core.quotepath=false -c commit.gpgsign=false @GitArgs
  if ($LASTEXITCODE -ne 0) { throw "git $($GitArgs -join ' ') failed ($LASTEXITCODE)" }
  $out
}

# Starts Unity and waits. Only the process tree started here is ever killed.
function Invoke-Unity([string]$Unity, [string]$Arguments, [int]$TimeoutSec) {
  $p = Start-Process -FilePath $Unity -ArgumentList $Arguments -PassThru -WindowStyle Hidden
  $null = $p.Handle   # keeps ExitCode readable
  if (-not $p.WaitForExit($TimeoutSec * 1000)) {
    & taskkill /PID $p.Id /T /F | Out-Null
    return 'timeout'
  }
  $p.ExitCode
}
