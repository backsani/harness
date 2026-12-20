# unity-debug — Unity 디버깅 팀

재현이 불안정하거나 원인을 모르는 Unity 버그를 추적하는 Claude Code 플러그인이다.

## 사용
Unity 프로젝트 폴더에서 Claude Code를 열고 입력한다.

```
/unity-debug:start 스테이지를 다시 시작하면 가끔 HUD에서 NullReferenceException이 나요
```

중단한 작업은 `/unity-debug:start <bug-id> 이어서`로 계속한다.

## 설치
`my-ai-harness` 폴더에서 한 번만 실행한다.

```powershell
claude plugin marketplace add ./
```

```powershell
claude plugin install unity-debug@my-ai-harness
```

이 폴더의 파일을 고치면 새 세션이나 `/reload-plugins` 후에 반영된다. 제거는 `claude plugin uninstall unity-debug@my-ai-harness`로 한다.

## 팀 모드 (선택)
재현 담당과 로그 분석 담당이 직접 대화하게 하려면 해당 프로젝트의 `.claude/settings.local.json`에 추가한다. 실험 기능이며, 켜면 그 세션의 다른 작업에서도 이름 붙은 서브에이전트가 팀원으로 실행된다.

```json
{ "env": { "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1" } }
```

켜지 않아도 메인 세션이 중계하는 방식으로 동작한다.

## 파일이 생기는 곳
| 위치 | 내용 |
|---|---|
| `<프로젝트>/_workspace/bug-<id>/` | 기록, 로그, 패치, 보고서. Git에서 자동 제외 |
| `C:\Users\<사용자>\UnityDebug\<프로젝트>-<id>\` | 디버그용 사본. 승인 없이 지우지 않음 |

원본 게임 파일은 마지막에 승인한 뒤에만 바뀐다. 사본 위치는 환경 변수 `UNITY_DEBUG_ROOT`로 바꿀 수 있다.

## 필요한 것
- Windows PowerShell 5.1, Git for Windows
- 프로젝트와 같은 버전의 Unity Editor

## 한계
- 자동 재현은 Editor의 EditMode와 PlayMode만 지원한다. 빌드와 실기기 버그는 수동으로 3회 확인한다.
- 쓰기 제한 훅은 Edit와 Write에만 적용된다. Bash로 쓰는 것은 막지 못한다.
- 프로젝트의 `.gitignore`가 무시하는 파일과 이미지, 음원 같은 미디어 파일의 변경은 패치에 들어가지 않는다.

## 시험
Git Bash에서 실행한다. 실제 Unity는 필요 없다.

```bash
bash tests/test-guard.sh && bash tests/test-scripts.sh
```
