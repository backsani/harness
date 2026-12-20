# PreToolUse guard for Edit/Write. Exit 0 = allow, 2 = block. Any doubt about a team agent's write blocks it.
$isTeam = $false
try {
  . (Join-Path $PSScriptRoot '..\scripts\common.ps1')
  $raw = (New-Object IO.StreamReader ([Console]::OpenStandardInput()), ([Text.Encoding]::UTF8)).ReadToEnd()
  try { $in = $raw | ConvertFrom-Json } catch { $isTeam = $raw -match '"agent_type"\s*:\s*"unity-debug:'; throw 'unreadable hook input' }
  if ("$($in.agent_type)" -notmatch '^unity-debug:(.+)$') { exit 0 }
  $isTeam = $true
  $agent = $Matches[1]
  $path = if ($in.tool_input.file_path) { $in.tool_input.file_path } else { $in.tool_input.notebook_path }
  if (-not $path) { throw 'no file path' }
  if (-not [IO.Path]::IsPathRooted($path)) { $path = Join-Path $in.cwd $path }
  $path = [IO.Path]::GetFullPath($path)

  $allowed = $false
  $why = 'outside the folders this role may write to'
  $root = Get-DebugRoot
  if (Test-Inside $path $root) {
    $parts = $path.Substring($root.Length + 1).Replace('\', '/') -split '/', 2
    $rel = if ($parts.Count -eq 2) { $parts[1] } else { '' }
    $inRepro = $rel -like 'Assets/Tests/BugRepro/*'
    if (-not $rel -or $rel -match '^(Library|Temp|Logs|obj|\.git)/' -or $rel -match '\.meta$') { $why = 'generated files and .meta files belong to Unity' }
    elseif ($rel -match '\.(unity|prefab)$') { $why = 'scenes and prefabs are not edited as text; report the needed change to the main session' }
    elseif ($agent -eq 'reproducer') { $allowed = $inRepro }
    elseif ($agent -eq 'fixer') { $allowed = -not $inRepro; if ($inRepro) { $why = 'the repro test is frozen' } }
  } elseif ($path -match '^(.+\\_workspace\\bug-[a-z0-9-]+)\\(.+)$' -and (Test-Path -LiteralPath (Join-Path $Matches[1] 'session.json'))) {
    $rel = $Matches[2].Replace('\', '/')
    if ($rel -match '^(session\.json|gate-[^/]*\.json|fix\.patch|\.gitignore|(runs|backup)/.*)$') { $why = 'only the scripts write this file' }
    else {
      $allowed = switch ($agent) {
        'reproducer' { $rel -in 'reproduction.md', 'reproduction.ps1' }
        'log-analyst' { $rel -eq 'log-analysis.md' }
        'hypothesis-verifier' { $rel -eq 'hypotheses.md' -or $rel -like 'experiments/*' }
        default { $false }
      }
    }
  }
  if ($allowed) { exit 0 }
  [Console]::Error.WriteLine("unity-debug: $agent cannot write $path ($why)")
  exit 2
} catch {
  if (-not $isTeam) { exit 0 }
  [Console]::Error.WriteLine("unity-debug: write blocked, the guard could not decide ($($_.Exception.Message))")
  exit 2
}
