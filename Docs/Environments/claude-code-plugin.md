# Claude Code 플러그인

- id: claude-code-plugin
- 적용 버전: Claude Code 2.1.353

## Detection
- `.claude-plugin/plugin.json` 또는 `.claude-plugin/marketplace.json`
- 여러 프로젝트에서 호출할 에이전트, 스킬, 훅을 만드는 요청

## Facts to read
- `claude --version`: 설치된 버전
- `.claude-plugin/plugin.json`: 이름, 버전, 구성 요소 경로
- `.claude-plugin/marketplace.json`: 마켓플레이스 이름, 플러그인 `source`
- `~/.claude/settings.json`의 `enabledPlugins`, `extraKnownMarketplaces`: 이미 등록된 항목과 이름 충돌

## Design topics
- 배포 방식 (로컬 마켓플레이스 / Git 마켓플레이스 / `--plugin-dir`)
- 설치 범위 (user / project / local)
- 스킬 호출 방식 (사용자 전용 / Claude 자동 호출 허용)
- 에이전트별 도구, 모델, 실행 방식 (서브에이전트 / 에이전트 팀)
- 훅의 적용 범위와 실패했을 때의 동작
- 사용자 프로젝트에 남기는 파일의 위치

## Structure terms
- module = 플러그인
- entry point = `skills/<이름>/SKILL.md`
- data asset = 스킬의 템플릿과 참고 문서
- `Project_Structure.md`와 `Docs/`는 저장소 루트에 둔다. 플러그인 폴더 안에는 두지 않는다.

## Never edit by hand
- `~/.claude/plugins/` 아래의 설치 캐시, `installed_plugins.json`, `known_marketplaces.json`: Claude Code가 관리한다.

## Tool-only operations
- 마켓플레이스 등록, 설치, 제거는 `claude plugin` 명령으로 한다.
- CLI를 쓸 수 없으면 실행할 명령을 사용자에게 알려 준다.

## Work rules
- `.claude-plugin/`에는 매니페스트만 둔다. `skills/`, `agents/`, `hooks/`는 플러그인 루트에 둔다.
- 플러그인 안의 파일은 `${CLAUDE_PLUGIN_ROOT}`로 참조한다. 절대 경로를 쓰지 않는다.
- 플러그인 에이전트의 `hooks`, `mcpServers`, `permissionMode`는 무시된다. 훅은 `hooks/hooks.json`에 둔다.
- `disable-model-invocation: true`인 스킬은 에이전트의 `skills`로 미리 불러올 수 없다.
- 훅은 플러그인을 켠 모든 프로젝트에서 실행되므로, 대상이 아닌 작업은 바로 통과시킨다.

## Verification
- `claude plugin validate <경로>`로 매니페스트와 구조를 확인한다.
- 새 세션에서 로드해 스킬과 에이전트가 보이는지 확인한다.
- 훅과 스크립트는 입력을 직접 넣어 허용과 차단을 모두 시험한다.
- 확인할 수 없으면 검증하지 않았다고 밝힌다.

## Skeleton
- `.claude-plugin/plugin.json`과 마켓플레이스 항목
- 스킬, 에이전트, 훅, 스크립트 파일
- 설치와 호출 방법을 적은 `README.md`
