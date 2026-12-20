---
name: unity-ui
description: Define one UI style for a Unity project from a Color Hunt palette (design tokens, WCAG AA contrast, 9-slice sprites, UITheme / USS), store it in Project_Structure.md so every later UI follows it, and make UI images in that style. Invoke with /unity-ui.
disable-model-invocation: true
---

# unity-ui

Give a Unity project one UI style and keep every UI image and screen inside it.

Respond in Korean. No preamble, no recaps, no closers. Start with the content, end when it is done.

The style has two layers:
- **Engine-neutral**: palette, color roles, derived colors, contrast, typography, spacing, radius, shadow, component list. Stored as tokens.
- **Unity**: sprites, import settings, `UITheme` asset or `Theme.uss`.

`scripts/make_ui_sprites.py` in this skill's folder (Python 3 + Pillow) does all color math and drawing. Never hand-pick derived colors or draw sprites another way; run the script so the result is reproducible.

## Where the style lives

| What | Where |
|---|---|
| Source of truth (human-readable) | Section `11. UI 스타일` of `Project_Structure.md` at the project root. If that file does not exist: `Docs/UI_Style.md` (same content), and when a `Project_Structure.md` is created later, section 11 links to it. |
| Tokens for the script | `Docs/UI/ui_tokens.json` |
| Preview | `Docs/UI/ui_preview.png` |
| Sprites | `Assets/UI/Sprites/` (9-slice), `Assets/UI/Icons/` (icons, decoration) |
| Theme | `Assets/UI/Theme/` (`UITheme.cs`, `UITheme.asset`, or `Theme.uss`) |

If `Project_Structure.md` already defines UI folders, use those instead of the defaults above and write the actual paths into section 11. `Docs/` and the document stay at the project root, never inside `Assets/`.

Section 11 and `ui_tokens.json` must always agree. When one changes, update the other in the same step.

## Pick the mode

Read `Project_Structure.md` section 11 (or `Docs/UI_Style.md`).
- No style yet → **Mode A**.
- Style exists → **Mode B**. If the user asks to change the style itself ("팔레트 바꿔 줘"), run Mode A again from step A1 and treat it as a design decision (record `D-xxx`, list every sprite that will be regenerated).

## Facts to read first (never ask the user)

- `Packages/manifest.json`: `com.unity.ugui` and/or UI Toolkit use (`*.uxml`/`*.uss` under `Assets/`). Decide UGUI vs UI Toolkit from the files; if both exist, follow what `Project_Structure.md` says the game uses.
- `Project_Structure.md` sections 1, 2, 8: namespaces, folder rules, assembly (asmdef) for UI code.
- `GameDesign/Project_Image.md` if it exists (LoopGameMaker projects): `## 아트 스타일` (pixel or illustration) and `## 팔레트` (the game's art palette).
- Canvas Scaler reference resolution if a UI canvas already exists (through Unity MCP); default 1920×1080.

## Mode A. Define the style

### A1. Palette

1. If the user gave a Color Hunt URL (`https://colorhunt.co/palette/<24 hex>`) or 4 hex colors, use them. Skip to A2.
2. Otherwise ask one question round (❓ format below): mood or Color Hunt tag (pastel, vintage, retro, neon, gold, light, dark, warm, cold, summer, fall, winter, spring, happy, nature, earth, night, space, rainbow, gradient, sunset, sky, sea, kids, skin, food, cream, coffee, wedding, christmas, halloween).
3. Open `https://colorhunt.co/palettes/<tag>` with a browser tool available in this session (the list is rendered by JavaScript; a plain HTTP fetch returns no palettes). Collect 8-12 palette ids from the page.
   - If `Project_Image.md` has a palette, rank them: `python make_ui_sprites.py score --game <hex...> --candidate <id> --candidate <id> ...` and keep the top 3.
   - Otherwise pick 3 that differ in lightness and hue.
4. Show the 3 candidates (4 hex each, link, one line on the feel) and let the user choose.
5. If no browser tool is available, ask the user to paste a Color Hunt palette URL.

The UI palette is for UI only. Never add it to `Project_Image.md`'s `## 팔레트`; character and map art keep their own palette.

### A2. Tokens

```
python <skill>/scripts/make_ui_sprites.py derive <url-or-4-hex> --style <pixel|illustration> --name "<game> UI" --url <colorhunt url> -o Docs/UI/ui_tokens.json
```

- `--style`: `pixel` if `Project_Image.md` says pixel art, otherwise `illustration`.
- The script assigns roles (background = lightest color if light enough, else darkest; primary = most saturated; accent = most different from primary; secondary = the rest) and derives surface, surfaceAlt, inputFill, text, textMuted, borders, textOn*, hover/pressed, disabled, success/warning/error.
- It fixes contrast to WCAG AA (text 4.5:1, large text and status colors 3:1) by moving derived colors, never the 4 palette colors. Exit code 2 = some pair still fails: show the failing pairs and propose `--roles` (explicit order, e.g. `background,primary,secondary,accent`) or another palette.
- Show the role assignment as a ❓ question worded so "예" accepts it. Re-run with `--roles` if the user changes it.
- One theme only. Make a second (dark/light) token file only when the user asks: derive again with the background role moved, save as `ui_tokens.dark.json`.

Defaults in the token file (edit the JSON when the user wants different values):
- Typography at 1920×1080: title 48, subtitle 32, body 24, caption 18, line height 1.3. Font: empty = project default (TextMeshPro font asset if present).
- Spacing scale 4, 8, 12, 16, 24, 32, 48. Radius 12 (illustration) / 0 with stepped corners (pixel). Border 1px. Shadow 2px down, 30% black (illustration) / 2px darker band (pixel).
- Base components (64×64, 9-slice border 16): panel, panel_alt, button normal/hover/pressed/disabled, button_secondary, tab active/inactive, input, input_focus, bar_bg/bar_fill (64×24), checkbox off/on (32×32), divider.

### A3. Preview and approval

```
python <skill>/scripts/make_ui_sprites.py build Docs/UI/ui_tokens.json -o Docs/UI/sprites --preview Docs/UI/ui_preview.png
```

Show `ui_preview.png` to the user (read the image and send it). It holds every color token, the components stretched with 9-slice, text samples and the contrast table. Do not import anything into Unity before the user approves. Apply corrections by editing the tokens and rebuilding.

### A4. Save

1. Write section 11 (format below) into `Project_Structure.md`, or `Docs/UI_Style.md` if there is none.
2. Add a `D-xxx` entry to section 9 (palette chosen, why, alternatives shown) and a line to section 10, when `Project_Structure.md` exists.

### A5. Unity

Copy the approved PNGs from `Docs/UI/sprites/` to the sprite folder, then follow **Unity output**.

## Mode B. Make UI in the style

For any UI image or screen request:

1. Read section 11 and `Docs/UI/ui_tokens.json`. Use only token colors, sizes and components. No new hex values, font sizes, radii or spacings outside the tokens.
2. If the request needs something the tokens lack (a new color role, a round icon button, a larger panel frame), propose the token or component addition first, as a ❓ question. After approval add it to `ui_tokens.json` (`colors` or `components`) and to section 11.
3. **Shapes** (panels, buttons, frames, bars, tabs, badges): add a `components` entry and run `build`. Component fields: `name`, `w`, `h`, `slice` (9-slice border px, 0 = none), `shape` (`rect` | `tab` | `pill` | `check` | `line`), `fill` and `border` (token names), optional `shadow`, `radius`, `borderWidth`, `offsetY`, `mark`.
4. **Icons and decoration**: generate with an image-generation tool in this session (for example the `unityImageAi` MCP). Every prompt contains:
   - the style sentence from section 11 (and `Project_Image.md`'s `## 아트 스타일` when present),
   - "Use only these colors: <primary> <secondary> <accent> <text> ...",
   - transparent background, no text, the target size.
   If no image-generation tool exists in this session, write the prompts to `GameDesign/UI_Prompts.md` (or `Docs/UI/UI_Prompts.md` when there is no `GameDesign/`) and list them under 수동 작업. Generated images do not keep hex colors exactly; check them against the preview and say so when they drift.
5. Building screens, prefabs and UI scripts is code work: follow `/unity-dev` (plan, approval, prefab-first) and use the theme from **Unity output**. This skill only supplies the style and images.
6. Rebuild the preview after any token change and show it before importing.

## Unity output

Detect the UI system (see "Facts to read first").

### UGUI (default)

- Sprites go to the sprite folder. Import settings through Unity MCP (never edit `.meta` files): Texture Type `Sprite (2D and UI)`, Sprite Mode `Single`, Mesh Type `Full Rect`, Sprite Border from `slices.json` (L, B, R, T), Filter Mode `Point` for pixel / `Bilinear` for illustration (also in `slices.json`), Compression `None`, Generate Mip Maps off, Pixels Per Unit 100.
- Images that use 9-slice sprites use Image Type `Sliced`.
- Create `UITheme.cs` in the UI assembly and namespace the project uses (default `<RootNamespace>.UI`), then a `UITheme.asset` through Unity MCP with every field filled from the tokens:

```csharp
using UnityEngine;

namespace Game.UI
{
    [CreateAssetMenu(menuName = "UI/UI Theme", fileName = "UITheme")]
    public sealed class UITheme : ScriptableObject
    {
        [Header("Palette")]
        public Color primary, secondary, accent, background;
        [Header("Surfaces")]
        public Color surface, surfaceAlt, inputFill, border, disabled;
        [Header("Text")]
        public Color text, textMuted, textDisabled, textOnPrimary, textOnSecondary, textOnAccent;
        [Header("States")]
        public Color primaryHover, primaryPressed;
        [Header("Status")]
        public Color success, warning, error;

        [Header("Typography (px at reference resolution)")]
        public TMPro.TMP_FontAsset font;   // drop this field if the project has no TextMeshPro
        public float titleSize = 48, subtitleSize = 32, bodySize = 24, captionSize = 18;

        [Header("Sprites")]
        public Sprite panel, panelAlt, buttonNormal, buttonHover, buttonPressed, buttonDisabled, buttonSecondary;
        public Sprite tabActive, tabInactive, input, inputFocus, barBackground, barFill, checkboxOff, checkboxOn, divider;
    }
}
```

  Add a field for every component and color added later in Mode B. Button transitions use Sprite Swap (normal/hover/pressed/disabled sprites) rather than color tint, so the look matches the preview.
- If Unity MCP is unavailable: write `UITheme.cs`, copy the PNGs, and list the import settings and asset creation under 수동 작업. State that compilation was not verified.

### UI Toolkit

- Write `Assets/UI/Theme/Theme.uss`: a `:root` block with one variable per color token (`--color-primary: #6A2C70;`), font sizes (`--font-title: 48px;`), spacing (`--space-4: 16px;`), radius (`--radius: 12px;`), and classes for the components using `background-image: url(...)` with `-unity-slice-left/right/top/bottom` from `slices.json`.
- Sprites still need import settings (Sprite, Full Rect, filter mode) through Unity MCP.

### Verification

- After writing C#, let Unity refresh and compile through MCP and read the console; fix every error.
- Check through MCP that every imported sprite has the border from `slices.json`.
- Without Unity MCP: say that compilation and import were not verified.

## Section 11 format

Write this in Korean into `Project_Structure.md` (or `Docs/UI_Style.md`). Keep the code values exactly as the tokens.

````markdown
## 11. UI 스타일
> UI 이미지·화면 작업 전에 이 절과 `Docs/UI/ui_tokens.json`을 읽는다. 여기에 없는 색·크기·컴포넌트는 쓰지 않고, 필요하면 토큰 추가를 먼저 제안한다.

- 출처: <Color Hunt URL> (`#.. #.. #.. #..`)
- 그림체: illustration | pixel / 테마: light | dark
- UI 시스템: UGUI | UI Toolkit, 기준 해상도 1920×1080
- 파일: 토큰 `Docs/UI/ui_tokens.json`, 미리보기 `Docs/UI/ui_preview.png`, 스프라이트 `Assets/UI/Sprites/`, 아이콘 `Assets/UI/Icons/`, 테마 `Assets/UI/Theme/UITheme.asset`
- 생성 스크립트: `unity-ui` 스킬의 `scripts/make_ui_sprites.py` (`derive` → `build`)

### 색 토큰
| 토큰 | 값 | 용도 |
|---|---|---|
| primary | #6A2C70 | 주 버튼, 활성 탭 |
| ... | | |

### 명암비 (WCAG AA)
- text/background 14.7, textOnPrimary/primary 8.6, ... (모두 통과 | 미달 항목과 사유)

### 타이포그래피·간격·형태
- 글꼴: <font asset> / 제목 48, 부제 32, 본문 24, 캡션 18, 줄 간격 1.3
- 간격: 4, 8, 12, 16, 24, 32, 48
- 모서리 12px, 테두리 1px, 그림자 아래 2px 30%

### 컴포넌트
| 이름 | 크기 | 9-slice | 채움 / 테두리 | 쓰는 곳 |
|---|---|---|---|---|
| button_normal | 64×64 | 16 | primary / primaryBorder | 주 버튼 |

### 아이콘·장식 프롬프트 규칙
- 스타일 문장: "<one sentence>"
- 색 제한: primary, secondary, accent, text 만 사용. 배경 투명, 글자 없음.
````

## Question format

```
❓ **Q1** - **<question title>**: <question body, choices if any>

➡️ <your recommended answer, with a one-line reason>
```

Word each question so "예" accepts the recommendation. The user may answer by number. Ask only for decisions; look up facts yourself.

## Answer format

When the work is done, answer with these sections only:

```
## UI 스타일          ← Mode A, or when tokens changed
- 팔레트: <url> / 역할: primary #.., secondary #.., accent #.., background #..
- 명암비: 모두 통과 | 미달 항목

## 생성 파일
<short tree of what was created or changed>

## 수동 작업          ← only what could not be done with the tools in this session
1. ...

## 구조 문서 변경
- ...
```

Rules:
- Never edit `.meta`, `.unity` or `.prefab` files as text. Editor work goes through Unity MCP.
- Never import into Unity before the user approved the preview.
- Never change the 4 palette colors to fix contrast; change derived tokens or the role assignment.
