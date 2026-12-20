# my-ai-harness

직접 만든 Claude Code 에이전트 팀과 스킬을 모아 둔 저장소입니다.

- **팀** (`team/`): 여러 에이전트가 역할을 나눠 일합니다. 플러그인으로 설치해 어느 프로젝트에서나 호출합니다.
- **스킬** (`skills/`): Claude 한 명이 따르는 작업 절차입니다. 필요한 것만 골라 설치합니다.

## 한눈에 보기

| 하고 싶은 일 | 사용할 것 | 호출 |
|---|---|---|
| 원인을 모르거나 가끔 나는 Unity 버그 추적 | Unity 디버깅 팀 | `/unity-debug:start <버그 설명>` |
| 새 프로젝트의 구조 설계 (환경 무관) | structured-design | `/structured-design` |
| 구조 문서에 맞춰 코드 수정 (환경 무관) | structured-dev | `/structured-dev` |
| 새 Unity 프로젝트의 구조 설계 | unity-design | `/unity-design` |
| Unity 프로젝트의 코드 수정 | unity-dev | `/unity-dev` |
| Unity UI 스타일과 UI 이미지 제작 | unity-ui | `/unity-ui` |
| 메모를 티스토리 글로 작성 | tistory-post | `/tistory-post <파일> [블로그 주소]` |

모두 직접 호출할 때만 실행됩니다.

## 팀

### Unity 디버깅 팀 (`unity-debug`)

재현이 불안정하거나 원인을 모르는 Unity 버그를 추적합니다. 간단한 버그라면 팀을 부르지 않고 바로 처리합니다.

| 에이전트 | 역할 |
|---|---|
| `reproducer` | 버그를 자동 테스트로 재현 |
| `log-analyst` | 로그를 비교해 이상 지점과 다음 재현 조건 제안 |
| `hypothesis-verifier` | 가설을 세우고 반증, 수정 내용 검토 |
| `fixer` | 증거로 확정된 원인만 수정 |

진행 순서는 **준비 → 관찰 → 가설 → 수정-검증 → 정리**입니다.

- 3회 연속 재현돼야 원인 분석으로 넘어가고, 수정 후 3회 연속 정상이어야 통과합니다. 판정은 스크립트가 합니다.
- 작업은 프로젝트 사본에서 하고, 원본 게임 파일은 승인한 뒤에만 바꿉니다.
- Windows, Git for Windows, 프로젝트와 같은 버전의 Unity Editor가 필요합니다.

스크립트와 훅, 실제 Unity에서의 게이트 동작은 확인했습니다. 에이전트들이 버그 하나를 처음부터 끝까지 해결하는 과정은 아직 시험하지 않았습니다.

자세한 사용법: [team/UnityDebuggingTeam/README.md](team/UnityDebuggingTeam/README.md)

## 스킬

### 구조 설계와 개발

설계 스킬이 질문을 주고받으며 구조를 정해 `Project_Structure.md`에 기록하고, 개발 스킬이 그 문서를 읽고 필요한 파일만 고칩니다.

| 설계 | 개발 | 대상 |
|---|---|---|
| [structured-design](skills/structured-skills/structured-design/SKILL.md) | [structured-dev](skills/structured-skills/structured-dev/SKILL.md) | 모든 환경. 환경별 규칙은 `environments/`의 프로필에서 읽음 |
| [unity-design](skills/unity-skills/unity-design/SKILL.md) | [unity-dev](skills/unity-skills/unity-dev/SKILL.md) | Unity 전용 |

- 설계 스킬은 폴더, 인터페이스, 빈 클래스 같은 **뼈대까지만** 만듭니다. 기능 구현은 개발 스킬이 맡습니다.
- 개발 스킬은 한 번 호출하면 그 세션 동안 유지됩니다. "기본 모드"라고 하면 꺼집니다.

### [unity-ui](skills/unity-skills/unity-ui/SKILL.md)

Color Hunt 팔레트로 프로젝트의 UI 스타일을 정하고, 그 스타일에 맞는 9-slice 스프라이트, 아이콘, 테마를 만듭니다. Python 3와 Pillow가 필요합니다.

### [tistory-post](skills/tistory-skills/tistory-post/SKILL.md)

`.docx`나 `.txt` 메모를 블로그의 기존 문체에 맞춰 글로 다듬고, 승인하면 비공개로 올립니다. 처음 쓰는 블로그는 공개 글을 분석해 전용 스타일 스킬을 먼저 만듭니다. Python 3와 티스토리 MCP 서버가 필요합니다.

## 설치

아래 명령은 이 폴더에서 PowerShell로 실행합니다.

### 팀

처음 한 번 이 폴더를 마켓플레이스로 등록합니다.

```powershell
claude plugin marketplace add ./
```

```powershell
claude plugin install unity-debug@my-ai-harness
```

설치한 뒤 새 세션부터 쓸 수 있습니다. 플러그인은 이 폴더를 직접 읽으므로, 폴더를 옮기거나 이름을 바꾸면 다시 등록해야 합니다.

### 스킬

`skills/`에 두는 것만으로는 실행되지 않습니다. 쓸 스킬의 폴더를 `~/.claude/skills/`로 복사합니다. 같은 이름의 스킬이 있으면 덮어씁니다.

```powershell
Copy-Item "skills\unity-skills\unity-ui" "$HOME\.claude\skills" -Recurse -Force
```

복사 방식이므로 여기서 스킬을 고치면 다시 복사해야 반영됩니다.

## 폴더 구조

```text
my-ai-harness/
├── .claude-plugin/          팀을 설치하기 위한 마켓플레이스 정보
├── team/
│   └── UnityDebuggingTeam/  Unity 디버깅 팀
├── skills/
│   ├── structured-skills/   structured-design, structured-dev
│   ├── unity-skills/        unity-design, unity-dev, unity-ui
│   └── tistory-skills/      tistory-post
└── Docs/Environments/       structured 스킬용 환경 프로필
```

## 새로 추가할 때

- **팀**: `team/<이름>/`에 플러그인을 만들고 [marketplace.json](.claude-plugin/marketplace.json)의 `plugins`에 추가합니다.
- **스킬**: `skills/<묶음>/<스킬 이름>/SKILL.md`로 추가합니다.
- 추가한 뒤에는 이 README도 함께 고칩니다.
