---
name: start
description: 재현이 불안정하거나 원인을 모르는 Unity 버그를 디버깅 팀으로 추적한다. /unity-debug:start <버그 설명>으로 호출한다.
argument-hint: <버그 설명 또는 이어서 할 bug-id>
disable-model-invocation: true
---
# Unity 디버깅 팀 진행 절차

요청: $ARGUMENTS

메인 세션이 이 절차를 직접 진행한다. 감독자 에이전트를 만들지 않는다. 사용자에게는 한국어로, 단계가 바뀔 때만 짧게 알린다.

스크립트는 모두 이렇게 실행한다. `<bugDir>`은 절대 경로로 쓰고 따옴표로 감싼다.

```
powershell -NoProfile -ExecutionPolicy Bypass -File "${CLAUDE_PLUGIN_ROOT}/scripts/<이름>.ps1" ...
```

`warmup`, `repro-gate`, `run-tests`는 10분을 넘을 수 있으므로 **백그라운드로 실행하고 끝날 때까지 기다린다**. Unity를 쓰는 작업은 한 번에 하나만 실행한다.

## 지킬 것
- 단계 이동은 스크립트 종료 코드와 `gate-*.json`의 `verdict`만 보고 정한다. 에이전트의 "성공했다"는 말로 넘어가지 않는다.
- 게이트가 FAIL이면 같은 게이트를 그냥 다시 돌리지 않는다. 조건이나 코드를 바꾼 뒤 실행한다.
- 원본 프로젝트는 5단계에서 승인받기 전까지 수정하지 않는다. `_workspace/`만 예외다.
- 에이전트가 끝날 때마다 사본에서 `git status --short`로 예상 밖의 변경이 없는지 확인한다. 훅은 Bash로 쓰는 것까지 막지 못한다.
- 한도: 관찰 5회 왕복, 수정 3회. 넘으면 멈추고 모은 증거와 막힌 이유를 보고한다.

## 1단계. 준비
1. 현재 폴더에 `ProjectSettings/ProjectVersion.txt`가 없으면 멈추고 Unity 프로젝트에서 실행하라고 알린다.
2. `_workspace/bug-*/session.json`이 있고 요청이 그 버그면 새로 만들지 말고 이어서 한다. `report.md`의 진행 기록과 게이트 JSON으로 마지막에 끝난 단계를 찾는다.
3. 팀이 필요한지 정한다.

   | 상황 | 처리 |
   |---|---|
   | 컴파일 오류, 오타, 빠진 참조, 스택 트레이스만으로 원인이 명확한 예외 | 이 절차를 끝내고 메인 세션이 직접 처리 |
   | 항상 재현되지만 원인을 모름 | 2단계에서 `reproducer`만 사용 |
   | 가끔 발생하거나 원인 후보가 여럿 | 전체 절차 |
   | 빌드나 실기기에서만 발생 | 자동 재현 대신 로그 분석과 **수동 게이트** |

4. 재현에 꼭 필요한 정보가 없으면 한 번에 모아 묻는다. 기대 동작, 실제 동작, 발생 빈도, 씬과 진입 순서, 오류 원문, 마지막으로 정상이던 시점이 우선이다.
5. 버그 ID를 영어 소문자와 하이픈으로 정하고 `new-session -Project "<프로젝트>" -BugId <id>`를 실행한다.
   - 종료 코드 4: 용량을 알리고 승인받은 뒤 `-AllowLarge`를 붙인다.
   - 종료 코드 3: 맞는 Editor가 없다. 다른 버전으로 대신하지 말고 사용자에게 알린다.
6. 기록 폴더의 `input.md`를 채운다. 모르는 값은 "모름"으로 둔다.
7. `warmup -BugDir <bugDir>`을 실행한다. 컴파일 오류가 나면 원본도 그런지 확인하고 사용자에게 알린다.
8. `run-tests -BugDir <bugDir> -Platform EditMode -Label before`와 `PlayMode`를 차례로 실행해 수정 전 결과를 남긴다.

## 2단계. 관찰
**팀 기능이 켜져 있으면** `unity-debug:reproducer`와 `unity-debug:log-analyst` 에이전트 유형으로 팀원을 하나씩 만든다. 이름은 `reproducer`, `log-analyst`로 하고, 서로 `SendMessage`로 직접 주고받게 한다.

**꺼져 있으면** 두 유형을 서브에이전트로 번갈아 부르고, 한쪽의 결과를 다른 쪽에 전달한다.

두 경우 모두 `bugDir`, 사본 경로, 버그 요약, 남은 왕복 횟수를 전달한다.

- `reproducer`가 게임 코드용 asmdef를 요청하면 사용자에게 묻는다. 승인되면 메인 세션이 **사본에만** 추가한다.
- 준비됐다고 하면 `repro-gate -BugDir <bugDir> -Mode Reproduce`를 실행한다.

| 결과 | 다음 |
|---|---|
| PASS | 팀원을 종료하고 3단계로 |
| FAIL | 재현율을 높이도록 결과를 돌려준다. 왕복 1회로 센다 |
| INFRA_ERROR | 로그를 보고 환경 문제를 고친다 |
| REFUSED | 메시지대로 예상 밖의 변경을 정리한다 |

**수동 게이트:** 사용자에게 같은 절차를 3회 해 달라고 하고 결과를 `reproduction.md`에 적는다. 3회 모두 재현돼야 넘어간다. 수정 후에도 똑같이 확인하며, 보고서에 수동 확인이라고 밝힌다. 이 경우 `apply-fix`는 실행이 거부되므로, 사본의 변경 내용을 보여 주고 승인받은 파일만 원본에 옮긴다.

## 3단계. 가설
서브에이전트는 **이름을 붙이지 않고** 부른다. 팀 기능이 켜져 있으면 이름 붙은 서브에이전트가 팀원이 되기 때문이다.

1. `unity-debug:hypothesis-verifier`를 **작성 모드**로 한 번 부른다.
2. 상위 2~3개 가설마다 **반증 모드**로 새로 부른다. 맡은 가설만 알려 주고 다른 호출의 의견이나 메인 세션의 추측은 전달하지 않는다. 코드만 읽는 호출은 동시에 해도 되지만, Unity를 실행할 호출은 하나씩 부르고 실행을 허락한다고 적는다.
3. `experiments/*.md`를 모아 `hypotheses.md`의 판정을 채운다. `unity-rca`의 채택 조건을 모두 충족한 가설만 확정한다.

확정된 가설이 없으면 수정하지 않는다. 다른 가지로 가설을 다시 만들거나 2단계로 돌아간다. 같은 자리로 두 번 돌아오면 멈추고 보고한다.

## 4단계. 수정-검증 (최대 3회)
시도마다 `report.md`의 진행 기록에 번호와 결과를 적는다.

1. `unity-debug:fixer`를 새로 불러 확정된 가설, 증거, `bugDir`, 사본 경로를 준다.
2. `repro-gate -BugDir <bugDir> -Mode Verify`
3. `run-tests -BugDir <bugDir> -Platform EditMode -Label after -CompareTo before`와 `PlayMode`
4. `apply-fix -BugDir <bugDir>`을 **`-Apply` 없이** 실행해 `fix.patch`를 만든다.
5. `unity-debug:hypothesis-verifier`를 **수정 검토 모드**로 새로 부른다.

모두 통과하면 5단계로 간다. 하나라도 실패하면 `restore-copy -BugDir <bugDir> -Name attempt-<번호>`로 되돌리고 **3단계로** 돌아간다. 컴파일 오류 같은 단순 실수면 되돌리지 않고 `fixer`에게 바로 고치게 하되 시도 횟수에 넣는다. 3회 실패하면 멈춘다.

씬이나 프리팹을 바꿔야 하는 수정이면 멈추고, 사용자가 Editor에서 할 작업을 알려 주거나 Unity MCP 사용을 제안한다.

## 5단계. 정리
1. `report.md`를 채운다: 직접 원인, 근본 원인, 증거, 기각한 가설, 수정 내용, 확인하지 못한 것, 재발 방지책.
2. 바뀌는 파일, 핵심 변경, 게이트 결과를 보여 주고 원본에 적용할지 묻는다.
3. 승인받으면 `apply-fix -BugDir <bugDir> -Apply`를 실행한다. 이전 파일은 `backup/`에 남는다.
   - 종료 코드 2: 원본이 그사이 바뀌었다. 덮어쓰지 말고 충돌 파일을 알린다.
   - 사용자의 Editor가 열려 있으면 다시 컴파일된다고 알린다.
4. 재현 테스트를 회귀 테스트로 원본에 추가할지 따로 묻는다. 기본은 추가하지 않는다.
5. 사본 경로와 용량을 알리고 지워도 되는지 묻는다. 승인받은 경우에만 `session.json`에 적힌 사본 폴더를 지운다.
6. 원본의 커밋과 푸시는 사용자가 요청할 때만 한다.
