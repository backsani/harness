#!/usr/bin/env bash
# Tests the session, gate, test-run and apply scripts against a fake Unity. Run from Git Bash.
cd "$(dirname "$0")" || exit 1
T="$(mktemp -d)"; W="$(cygpath -m "$T")"; export UNITY_DEBUG_ROOT="$W/root"
S=../scripts; FU="$(cygpath -w "$PWD/fake-unity.cmd")"
ps() { local f=$1; shift; powershell -NoProfile -ExecutionPolicy Bypass -File "$S/$f.ps1" "$@" 2>&1; }
t() { # want description command...
  local want=$1 d=$2; shift 2; local o rc; o=$("$@"); rc=$?
  [ $rc = "$want" ] && echo "ok   $d" || echo "FAIL $d want=$want got=$rc: $o"
}
make() { # creates project and session, sets P B C
  P="$W/$1 게임"; B="$P/_workspace/bug-b1"; C="$W/root/$1 게임-b1"
  mkdir -p "$P/Assets" "$P/ProjectSettings" "$P/Packages" "$P/Library"; echo x > "$P/Library/big"
  echo 'm_EditorVersion: 2022.3.62f3' > "$P/ProjectSettings/ProjectVersion.txt"
  echo '{ "dependencies": {} }' > "$P/Packages/manifest.json"
  printf 'one\r\ntwo\r\n' > "$P/Assets/가.cs"; echo del > "$P/Assets/del.cs"
  ps new-session -Project "$P" -BugId b1 -Unity "$FU" > "$T/$1.log"
  sed -i "s/CHANGE_ME'  /NullReference'/; s/TimeoutSec = 900/TimeoutSec = 6/" "$B/reproduction.ps1"
  FAKE=pass ps warmup -BugDir "$B" >> "$T/$1.log"
}
gatecase() { # name mode-behaviour want
  make "$1"; export FAKE=$1 FAKE_CNT="$W/$1.cnt"; t "$2" "Reproduce gate: $1" ps repro-gate -BugDir "$B" -Mode Reproduce
}
main() {
  make main; cat "$T/main.log" | grep -q WARMUP_OK && echo "ok   session and warmup" || { echo FAIL session; cat "$T/main.log"; }
  [ ! -e "$C/Library/big" ] && grep -q test-framework "$C/Packages/manifest.json" && ! grep -q test-framework "$P/Packages/manifest.json" && echo "ok   copy rules" || echo "FAIL copy rules"
  t 2 "existing session refused" ps new-session -Project "$P" -BugId b1 -Unity "$FU"
  export FAKE=pass; t 3 "Verify before Reproduce refused" ps repro-gate -BugDir "$B" -Mode Verify
  t 0 "existing tests before" ps run-tests -BugDir "$B" -Platform EditMode -Label before
  echo hack >> "$C/Assets/가.cs"; export FAKE=bug; t 3 "game code change refused" ps repro-gate -BugDir "$B" -Mode Reproduce
  t 0 "restore" ps restore-copy -BugDir "$B" -Name H1
  mkdir -p "$C/Assets/Tests/BugRepro"; echo test > "$C/Assets/Tests/BugRepro/T.cs"
  t 0 "Reproduce PASS" ps repro-gate -BugDir "$B" -Mode Reproduce
  t 1 "Verify fails while the bug is there" ps repro-gate -BugDir "$B" -Mode Verify
  t 3 "apply refused without Verify PASS" ps apply-fix -BugDir "$B"
  export FAKE=pass; echo weaker >> "$C/Assets/Tests/BugRepro/T.cs"; t 3 "changed repro test refused" ps repro-gate -BugDir "$B" -Mode Verify
  ps restore-copy -BugDir "$B" -Name weak > /dev/null
  printf 'one\r\nfixed\r\n' > "$C/Assets/가.cs"; mkdir "$C/Assets/새"; echo n > "$C/Assets/새/n.cs"; rm "$C/Assets/del.cs"
  t 0 "Verify PASS" ps repro-gate -BugDir "$B" -Mode Verify
  t 0 "existing tests after" ps run-tests -BugDir "$B" -Platform EditMode -Label after -CompareTo before
  export FAKE=oldfail; t 1 "new failure found" ps run-tests -BugDir "$B" -Platform EditMode -Label after -CompareTo before
  cp "$P/Assets/가.cs" "$T/keep"; echo user >> "$P/Assets/가.cs"; t 2 "conflict detected" ps apply-fix -BugDir "$B"; cp "$T/keep" "$P/Assets/가.cs"
  t 0 "check only" ps apply-fix -BugDir "$B"; cmp -s "$T/keep" "$P/Assets/가.cs" && echo "ok   original untouched by check" || echo "FAIL original changed"
  t 0 "apply" ps apply-fix -BugDir "$B" -Apply
  cmp -s "$C/Assets/가.cs" "$P/Assets/가.cs" && [ -e "$P/Assets/새/n.cs" ] && [ ! -e "$P/Assets/del.cs" ] && [ ! -e "$P/Assets/Tests" ] && cmp -s "$T/keep" "$B/backup/Assets/가.cs" && echo "ok   applied exactly, with backup" || echo "FAIL apply result"
}
{ main & (gatecase flaky 1) & (gatecase pass 1; gatecase zero 2) & (gatecase other 2; gatecase none 2) & (gatecase hang 2) & wait; } | tee "$T/out"
! grep -q FAIL "$T/out"
