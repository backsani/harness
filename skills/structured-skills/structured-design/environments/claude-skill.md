# Claude Code Skill

- id: claude-skill
- 적용 버전: Claude Code 2.x (SKILL.md frontmatter 기반 스킬)

## Detection
- 작업 대상에 `SKILL.md`(YAML frontmatter + 본문)가 있거나 만들려는 것이 스킬이다.
- 폴더: `~/.claude/skills/<name>/`, 프로젝트의 `.claude/skills/<name>/`, 스킬 저장소의 `<group>-skills/<name>/`
- 세션에 Skill 도구가 있고 사용자가 "스킬"을 만들거나 고치라고 한다.

## Facts to read
- 설치된 개인 스킬 목록: `~/.claude/skills/` (이름 충돌 확인)
- 스킬 저장소가 있으면 그 `Project_Structure.md`와 기존 스킬 폴더 구성(설치 방식, 공통 규칙)
- 스킬이 쓸 MCP 도구와 CLI: 세션에 있는 도구 이름과 인자 (가정하지 말고 스키마를 확인)
- 보조 스크립트 런타임: `python --version`, 이미 깔린 패키지 (외부 패키지 의존 여부 판단용)

## Design topics
- 호출 방식: 사용자 전용(`disable-model-invocation: true`) / 모델 자동 호출 허용, 인자(`$ARGUMENTS`) 형식
- 스킬 분할: 진입 스킬 하나 vs 여러 스킬, 스킬 간 호출(Skill 도구) 규약
- 런타임 생성물: 스킬이 실행 중에 만드는 파일·스킬이 있으면 위치, 형식, 재생성 조건
- 점진적 공개: `SKILL.md`에 둘 것과 보조 파일로 뺄 것(필요할 때만 읽게)
- 상태 유지(persistence): 한 번 호출로 끝나는지, 세션 내내 규칙이 유지되는지
- 외부 부작용: 발행·전송·삭제처럼 되돌리기 어려운 동작 전 사용자 승인 단계
- 응답 언어와 출력 형식

## Structure terms
- 모듈 = 스킬 폴더, 인터페이스 = 스킬 간 파일·인자 규약, 진입점 = `SKILL.md`
- 데이터 정의 = 스킬이 읽고 쓰는 파일의 형식(템플릿, JSON 스키마)
- `Project_Structure.md`는 스킬 저장소 루트에 둔다. 저장소가 없으면 진입 스킬 폴더 안에 둔다.

## Never edit by hand
- `~/.claude/plugins/` 아래(특히 `plugins/synced/`): 플러그인·동기화 관리 사본이라 덮어써진다. 원본 저장소를 고친다.
- 런타임 생성 스킬: 생성기 스킬이 다시 만들면 덮어써지므로, 규칙 변경은 생성기 쪽 템플릿에 반영한다.

## Tool-only operations
- 스킬 실행 확인은 Skill 도구(또는 사용자의 `/<name>` 입력)로만 가능하다. 세션에서 호출할 수 없으면 사용자에게 호출을 요청한다.
- 새로 설치한 스킬이 목록에 안 보이면 새 세션에서 확인하도록 안내한다.

## Work rules
- frontmatter: `name`은 폴더 이름과 같게(소문자·숫자·하이픈), `description`은 무엇을 언제 하는지 한 문단.
- 스킬 본문 지시문은 영어, 사용자 응답·생성 문서 내용은 한국어(저장소 관례가 다르면 따른다).
- 보조 스크립트는 표준 라이브러리만 쓴다. 외부 패키지가 꼭 필요하면 설계 결정으로 올린다.
- 경로는 `~` 또는 스킬 폴더 기준 상대경로로 쓰고 사용자 고유 절대경로를 하드코딩하지 않는다.
- 저장소 원본과 설치본(`~/.claude/skills/`)은 별도 사본이다. 수정 후 설치본으로 복사한다.

## Verification
- frontmatter YAML 파싱 확인(`---` 블록, 필수 키)
- 보조 스크립트를 샘플 입력으로 실행해 결과 확인
- 가능하면 Skill 도구로 실제 호출해 흐름 확인. 불가하면 "호출 검증 안 됨"이라고 밝힌다.

## Skeleton
- 각 스킬 폴더와 `SKILL.md`(frontmatter + 단계 머리말과 `TODO` 표시)
- 보조 파일(템플릿, 참고 문서)의 빈 틀
- 보조 스크립트의 CLI 인자 파싱과 함수 시그니처(본문은 `TODO`)
