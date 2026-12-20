#!/usr/bin/env bash
# Fast path: every Edit/Write in every project passes here, so leave before starting PowerShell
# unless one of this plugin's agents is mentioned. guard-write.ps1 makes the real decision.
input=$(cat)
case "$input" in
  *unity-debug:*) ;;
  *) exit 0 ;;
esac
here=$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))
printf '%s' "$input" | powershell -NoProfile -ExecutionPolicy Bypass -File "$here/guard-write.ps1"
[ $? -eq 0 ] || exit 2
