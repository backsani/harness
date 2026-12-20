# Copies a Unity project to the debug root and creates <project>/_workspace/bug-<id>/.
# Exit codes: 0 ok, 2 invalid input, 3 Editor not installed, 4 needs approval (large project)
param(
  [Parameter(Mandatory)][string]$Project,
  [Parameter(Mandatory)][string]$BugId,
  [string]$Unity,
  [switch]$AllowLarge,
  [int]$MaxMB = 2048
)
. "$PSScriptRoot\common.ps1"
function Stop-With([int]$Code, [string]$Message) { Write-Host $Message; exit $Code }

$Project = [IO.Path]::GetFullPath($Project).TrimEnd('\')
$versionFile = Join-Path $Project 'ProjectSettings\ProjectVersion.txt'
if (-not (Test-Path -LiteralPath $versionFile) -or -not (Test-Path -LiteralPath (Join-Path $Project 'Assets'))) { Stop-With 2 "NOT_A_UNITY_PROJECT: $Project" }
if ($BugId -cnotmatch '^[a-z0-9][a-z0-9-]{0,30}$') { Stop-With 2 'INVALID_BUG_ID: use lowercase letters, digits and hyphens (max 31)' }

$bugDir = Join-Path $Project "_workspace\bug-$BugId"
$copy = Join-Path (Get-DebugRoot) ((Split-Path $Project -Leaf) + "-$BugId")
if (Test-Path -LiteralPath (Join-Path $bugDir 'session.json')) { Stop-With 2 "SESSION_EXISTS: resume it or choose another id: $bugDir" }
if (Test-Path -LiteralPath $copy) { Stop-With 2 "COPY_EXISTS: $copy" }
if (Test-Inside $copy $Project) { Stop-With 2 'INVALID_DEBUG_ROOT: it is inside the project' }

$version = ([regex]::Match([IO.File]::ReadAllText($versionFile), 'm_EditorVersion:\s*(\S+)')).Groups[1].Value
if (-not $Unity) {
  $roots = @("$env:ProgramFiles\Unity\Hub\Editor")
  $second = "$env:APPDATA\UnityHub\secondaryInstallPath.json"
  if (Test-Path $second) { $r = [IO.File]::ReadAllText($second).Trim().Trim('"').Replace('\\', '\'); if ($r) { $roots += $r } }
  $Unity = $roots | ForEach-Object { Join-Path $_ "$version\Editor\Unity.exe" } | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (-not $Unity -or -not (Test-Path -LiteralPath $Unity)) { Stop-With 3 "EDITOR_NOT_FOUND: $version (do not use another version)" }

# Generated or unrelated folders at the project root, plus Git metadata at any depth
$skip = 'Library', 'Temp', 'Logs', 'obj', 'Build', 'Builds', 'MemoryCaptures', 'Recordings', '_workspace', '.vs' | ForEach-Object { Join-Path $Project $_ }
$bytes = 0
Get-ChildItem -LiteralPath $Project -Force | Where-Object { $_.FullName -notin $skip -and $_.Name -ne '.git' } | ForEach-Object {
  if ($_.PSIsContainer) { $bytes += (Get-ChildItem -LiteralPath $_.FullName -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum } else { $bytes += $_.Length }
}
$mb = [math]::Round($bytes / 1MB)
if ($mb -gt $MaxMB -and -not $AllowLarge) { Stop-With 4 "NEED_APPROVAL: project is $mb MB (limit $MaxMB MB). Ask the user, then add -AllowLarge" }
$drive = New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($copy))
if ($drive.AvailableFreeSpace -lt 3 * $bytes + 2GB) { Stop-With 2 "LOW_DISK_SPACE: project is $mb MB" }

New-Item -ItemType Directory -Force $copy | Out-Null
& robocopy $Project $copy /E /XJ /R:1 /W:1 /MT:8 /NFL /NDL /NJH /NJS /NP /XD $skip '.git' /XF '.git' | Out-Null
if ($LASTEXITCODE -ge 8) { Stop-With 2 "COPY_FAILED: robocopy $LASTEXITCODE (is a file locked?)" }

# Package fixes that exist in the copy only
$notes = @()
$manifest = Join-Path $copy 'Packages\manifest.json'
$text = [IO.File]::ReadAllText($manifest)
$packages = Join-Path $Project 'Packages'
$fixed = [regex]::Replace($text, '"file:(\.\.?/[^"]*)"', {
  param($m)
  $full = [IO.Path]::GetFullPath((Join-Path $packages $m.Groups[1].Value))
  if (Test-Inside $full $Project) { $m.Value } else { '"file:' + $full.Replace('\', '/') + '"' }
})
if ($fixed -ne $text) { $notes += 'external file: packages now use absolute paths'; $text = $fixed }
if ($text -notmatch '"com\.unity\.test-framework"') {
  $builtin = Join-Path (Split-Path $Unity) 'Data\Resources\PackageManager\Editor\manifest.json'
  $tf = if (Test-Path -LiteralPath $builtin) { (Read-Json $builtin).packages.'com.unity.test-framework'.version }
  if (-not $tf) { $tf = '1.1.33' }
  $comma = if ((ConvertFrom-Json $text).dependencies.PSObject.Properties.Name) { ',' } else { '' }
  $text = ([regex]'"dependencies"\s*:\s*\{').Replace($text, "`$0`n    `"com.unity.test-framework`": `"$tf`"$comma", 1)
  $notes += "added com.unity.test-framework $tf"
}
[IO.File]::WriteAllText($manifest, $text, (New-Object System.Text.UTF8Encoding $false))

# Local Git repository in the copy: byte-exact (no EOL or LFS filters), without generated files or large media
& git init -q $copy
if ($LASTEXITCODE) { Stop-With 2 'GIT_INIT_FAILED' }
$info = Join-Path $copy '.git\info'
New-Item -ItemType Directory -Force $info | Out-Null
$media = 'png jpg jpeg psd tga tif tiff exr hdr fbx blend wav mp3 ogg mp4 mov zip unitypackage ttf otf so a bundle aab apk' -split ' ' | ForEach-Object { "*.$_" }
$generated = '/Library/', '/Temp/', '/Logs/', '/obj/', '/UserSettings/', '/*.csproj', '/*.sln'
[IO.File]::WriteAllLines((Join-Path $info 'exclude'), [string[]]($generated + $media))
[IO.File]::WriteAllText((Join-Path $info 'attributes'), "* -text -filter -ident -working-tree-encoding`n")
$hooks = Join-Path $info 'no-hooks'; New-Item -ItemType Directory -Force $hooks | Out-Null
foreach ($kv in @('user.name', 'unity-debug'), @('user.email', 'unity-debug@localhost'), @('core.autocrlf', 'false'), @('core.safecrlf', 'false'), @('core.longpaths', 'true'), @('core.hooksPath', $hooks)) { & git -C $copy config $kv[0] $kv[1] }

$session = [ordered]@{ bugId = $BugId; project = $Project; copy = $copy; unity = $Unity; unityVersion = $version; sizeMB = $mb; notes = $notes; createdAt = (Get-Date).ToString('o') }
Invoke-CopyGit $session @('add', '-A') | Out-Null
Invoke-CopyGit $session @('commit', '-q', '-m', 'original') | Out-Null

New-Item -ItemType Directory -Force $bugDir | Out-Null
[IO.File]::WriteAllText((Join-Path $bugDir '.gitignore'), "*`n")
Copy-Item (Join-Path $PSScriptRoot '..\templates\*') $bugDir
Write-Json $session (Join-Path $bugDir 'session.json')
Write-Host "SESSION_READY`nbugDir: $bugDir`ncopy: $copy`nunity: $Unity`nsize: $mb MB"
$notes | ForEach-Object { Write-Host "note: $_" }
Write-Host 'next: warmup.ps1'
exit 0
