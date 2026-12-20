#!/usr/bin/env bash
# Feeds hook input to guard-write.sh and checks allow (0) / block (2). Run from Git Bash.
cd "$(dirname "$0")" || exit 1
T="$(mktemp -d)"; W="$(cygpath -m "$T")"; export UNITY_DEBUG_ROOT="$W/root"
C="$W/root/게임-b1"; B="$W/My 게임/_workspace/bug-b1"; mkdir -p "$C" "$B"; echo '{}' > "$B/session.json"
check() { # want agent path
  local a=""; [ -n "$2" ] && a="\"agent_type\":\"$2\","
  local out rc
  out=$(printf '{%s"cwd":"%s","tool_name":"Write","tool_input":{"file_path":"%s","content":"unity-debug:x"}}' "$a" "$C" "$3" | bash ../hooks/guard-write.sh 2>&1); rc=$?
  [ "$rc" = "$1" ] && echo "ok   $2 ${3#$W/}" || echo "FAIL want=$1 got=$rc $2 ${3#$W/} $out"
}
P=unity-debug
{
check 0 "" "$C/Assets/A.cs" &
check 0 "Explore" "C:/anything.txt" &
check 0 $P:reproducer "$C/Assets/Tests/BugRepro/T.cs" &
check 0 $P:reproducer "$B/reproduction.ps1" &
wait
check 2 $P:reproducer "$C/Assets/A.cs" &
check 2 $P:reproducer "$B/gate-reproduce.json" &
check 2 $P:reproducer "$W/My 게임/Assets/A.cs" &
check 0 $P:log-analyst "$B/log-analysis.md" &
wait
check 2 $P:log-analyst "$B/hypotheses.md" &
check 0 $P:hypothesis-verifier "$B/experiments/H1.md" &
check 2 $P:hypothesis-verifier "$C/Assets/A.cs" &
check 0 $P:fixer "$C/Assets/스크립트/A.cs" &
wait
check 0 $P:fixer "Assets/Rel.cs" &
check 2 $P:fixer "$C/Assets/Tests/BugRepro/T.cs" &
check 2 $P:fixer "$C/Assets/Tests/../Tests/BugRepro/T.cs" &
check 2 $P:fixer "$C/Assets/Main.unity" &
wait
check 2 $P:fixer "$C/Assets/A.cs.meta" &
check 2 $P:fixer "$C/Library/x" &
check 2 $P:fixer "$C/../../escape.cs" &
check 2 $P:unknown "$C/Assets/A.cs" &
wait
} | tee "$T/out"
printf '{"agent_type":"unity-debug:fixer", broken' | bash ../hooks/guard-write.sh 2>/dev/null; [ $? = 2 ] && echo "ok   broken input blocked" || echo "FAIL broken input" | tee -a "$T/out"
! grep -q FAIL "$T/out"
