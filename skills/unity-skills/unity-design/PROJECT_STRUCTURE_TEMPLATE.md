# Project_Structure.md template

Use this template when creating `Project_Structure.md`. Write the document's content in Korean; keep code identifiers, paths and signatures as they are in code.

Rules for the document:
- Location: project root, next to `Assets/`. Never inside `Assets/`.
- Purpose: let Claude find the files a task needs (and the files related to them) without exploring, keep new code consistent with the existing structure, and remember why the structure is the way it is.
- Sections 1-5 are the always-read core. Keep them compact.
- Section 6 holds signatures only. Never paste method bodies.
- Mark not-yet-implemented items with `(planned)`.
- Section 11 (UI style) is read only for UI work. Its values must match `Docs/UI/ui_tokens.json`. Write "없음" when the project has no UI and "(planned)" when the style is not defined yet.
- Size limit: when the document passes about 800 lines, move sections 6-9 of each system into `Docs/Structure/<SystemName>.md` (project root, not inside `Assets/`). In the main document, keep a one-line summary per system and a link to its file.

---

````markdown
# Project Structure

> Last updated: YYYY-MM-DD
> 작업 전 1~5번은 항상 읽고, 6~9번은 작업 대상 시스템과 관련된 부분만, 11번은 UI 작업일 때만 읽는다.

## 1. 프로젝트 개요
- 장르 / 핵심 게임 루프:
- 대상 플랫폼:
- Unity 버전:
- 렌더 파이프라인:
- 주요 패키지: (Input System, UniTask, VContainer 등 + 버전)

## 2. 폴더 구조
```
Assets/
└── _Project/
    ├── Scripts/
    │   ├── Core/        # 역할 한 줄
    │   └── ...
    ├── ScriptableObjects/
    ├── Prefabs/
    └── Scenes/
```

## 3. 어셈블리·네임스페이스
| Assembly (asmdef) | 경로 | 네임스페이스 | 참조하는 어셈블리 |
|---|---|---|---|

## 4. 핵심 흐름
### 초기화 순서
1. Bootstrap 씬 로드 → ...
### 게임 루프
- ...
### 씬 전환
- ...

## 5. 시스템 맵
| 시스템 | 책임 | 주요 파일 | 의존하는 시스템 | 이 시스템을 쓰는 곳 |
|---|---|---|---|---|
| Input | 입력을 게임 명령으로 변환 | `Scripts/Input/InputReader.cs` | - | Player, UI |

## 6. 인터페이스·클래스 구조
### <SystemName>
```csharp
namespace Game.Core
{
    public interface ISaveService
    {
        void Save(SaveData data);
        SaveData Load();
    }

    public sealed class JsonSaveService : ISaveService { /* signatures only */ }
}
```

## 7. 데이터 구조
- ScriptableObject: `EnemyData` (경로, 주요 필드, 용도)
- 저장 데이터: `SaveData` (필드, 직렬화 방식, 저장 위치)
- 주요 enum/struct:

## 8. 코딩 규칙
- 이름 규칙: (클래스 PascalCase, private 필드 _camelCase 등)
- 주석 언어:
- 비동기 처리 방식:
- 의존성 주입/참조 방식:
- 금지 사항: (예: FindObjectOfType 사용 금지)

## 9. 설계 결정 기록
### D-001: <결정 제목> (YYYY-MM-DD)
- 결정:
- 이유:
- 검토한 대안: (대안과 고르지 않은 이유)
- 결정 과정: (어떤 답변과 제약에서 이 결정으로 이어졌는지)
- 다시 검토할 조건: (예: 동시 접속 기능이 생기면)

## 10. 변경 이력
- YYYY-MM-DD: 한 줄 요약

## 11. UI 스타일
> UI 화면·이미지 작업 전에 이 절과 토큰 파일을 읽는다. 여기에 없는 색·크기·컴포넌트는 쓰지 않고, 필요하면 토큰 추가를 먼저 제안한다. `/unity-ui`가 작성·갱신한다. UI가 없는 프로젝트는 "없음", 아직 정하지 않았으면 "(planned)".

- 출처 팔레트: (Color Hunt URL, `#.. #.. #.. #..`)
- 그림체 / 테마: (illustration | pixel / light | dark)
- UI 시스템 / 기준 해상도:
- 파일: 토큰 `Docs/UI/ui_tokens.json`, 미리보기 `Docs/UI/ui_preview.png`, 스프라이트·아이콘·테마 경로

### 색 토큰
| 토큰 | 값 | 용도 |
|---|---|---|

### 명암비 (WCAG AA)
- (주요 조합과 비율, 미달 항목)

### 타이포그래피·간격·형태
- 글꼴 / 크기: 
- 간격:
- 모서리 / 테두리 / 그림자:

### 컴포넌트
| 이름 | 크기 | 9-slice | 채움 / 테두리 | 쓰는 곳 |
|---|---|---|---|---|

### 아이콘·장식 프롬프트 규칙
- 스타일 문장:
- 색 제한:
````
