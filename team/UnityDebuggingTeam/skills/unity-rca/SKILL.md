---
name: unity-rca
description: unity-debug 팀 에이전트가 읽는 Unity 버그 원인 분석 지식. Fishbone 가지, 반증 규칙, Unity 실행 규칙을 담는다.
user-invocable: false
disable-model-invocation: true
---
# Unity 원인 분석 지식

## 분석 순서
1. 변경점 분석: 마지막으로 정상이던 때 이후 바뀐 코드, 패키지, 설정, 에셋을 찾는다.
2. Fishbone: 아래 가지를 모두 검토해 후보를 넓힌다.
3. 반증: 후보마다 틀렸다는 증거를 먼저 찾는다.
4. 5 Whys: 채택된 원인에만 적용한다. 답마다 로그나 실험으로 확인한다.

## Fishbone

| 가지 | 대표 원인 | 확인 방법 |
|---|---|---|
| 실행 순서·생명주기 | `Awake`/`OnEnable`/`Start` 순서 가정, 파괴된 오브젝트 접근, 이벤트 구독 해제 누락 | 생성 순서 바꾸기, 프레임 번호 로그 |
| 시간·프레임 | `Update`와 `FixedUpdate` 혼용, `deltaTime` 누락, 코루틴과 async 경쟁 | 프레임률 30/60/144, 강제 지연, `Time.captureDeltaTime` |
| 상태·데이터 | `static`과 싱글턴 잔류, `ScriptableObject` 실행 중 변경, 저장 데이터, 풀 초기화 누락 | 첫 실행과 두 번째 실행 비교 |
| 씬·에셋·직렬화 | 참조 누락, 프리팹 오버라이드, GUID 충돌, 필드 이름 변경 | 씬·프리팹 YAML 읽기, 누락 스크립트 검색 |
| 물리·입력·렌더링 | 충돌 레이어, 빠른 물체의 관통, 입력 폴링 시점, 셰이더 변형 누락 | 설정 비교, 시드와 입력 고정 |
| 빌드·플랫폼 | IL2CPP, 코드 스트리핑, `#if UNITY_EDITOR`, 경로 대소문자 | Editor와 Player 로그 비교 |
| 환경·변경 | Unity나 패키지 버전, `Library/` 캐시, 문화권, 시간대 | 깨끗한 사본과 비교 |

## 채택 조건 (모두 충족)
- 원인을 켜면 증상이 나고, 끄면 사라지는 실험 결과가 있다.
- 가끔만 발생하는 이유까지 설명한다.
- 경쟁 가설이 아닌 이유에 증거가 있다.

증거 수준은 확인, 추정, 미확인으로 적는다. 첫 가설에 맞는 증거만 모으지 말고, 최근에 겪은 버그와 같다고 단정하지 않는다.

## 자주 놓치는 Unity 특성
- Domain Reload를 끄고 Play Mode에 들어가면 `static` 값과 이벤트 구독이 남는다. "두 번째 실행부터" 나면 먼저 확인한다.
- `UnityEngine.Object`는 파괴되면 `== null`이 참이지만 C# 참조는 남는다. `?.`와 `??`는 이 비교를 거치지 않는다.
- asmdef가 없는 게임 코드는 `Assembly-CSharp`에 들어가며, 테스트 asmdef에서 직접 참조할 수 없다. `Type.GetType("클래스, Assembly-CSharp")`이나 씬 로드로 확인한다.
- 처리되지 않은 예외와 `Debug.LogError`는 Test Framework에서 테스트 실패가 된다.

## 재현율과 반복 횟수
1회 재현율이 p일 때 반복 횟수 N은 `3/p` 이상으로 한다. 20%면 15회이고, 버그가 있는데 놓칠 확률은 약 3.5%다.

## Unity 실행 규칙
- 사본에서만 실행한다. 한 사본에 Unity는 동시에 하나만 실행한다.
- `-runTests`에 `-quit`을 붙이지 않는다. 렌더링 버그에는 `-nographics`를 쓰지 않는다.
- 배치 모드에서만 재현되지 않으면 그 사실을 단서로 기록한다.
- 직접 시작하지 않은 Unity 프로세스를 종료하지 않는다.
- `PlayerPrefs`와 저장 데이터는 원본 게임과 공유될 수 있으므로 지우지 않는다.

## 로그 위치 (Windows)
- 팀 실행: `<bugDir>\runs\<실행 ID>\unity.log`
- Editor: `%LOCALAPPDATA%\Unity\Editor\Editor.log`
- Player: `%USERPROFILE%\AppData\LocalLow\<회사명>\<제품명>\Player.log`
