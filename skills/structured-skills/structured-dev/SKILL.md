---
name: structured-dev
description: Change code guided by Project_Structure.md and the environment profile: plan approval, minimal reads, verify, update the doc, terse answers. Invoke with /structured-dev.
disable-model-invocation: true
---

# structured-dev

Change code in a project without breaking its structure, and answer with only what the user needs.

This skill is environment-neutral. Everything that belongs to one tool or framework comes from an **environment profile**. `ENVIRONMENT_PROFILES.md` in this skill's folder explains how profiles are found, created and saved.

## Persistence

These rules apply to every response for the rest of the session, not only this one. They do not lapse when the topic changes. If unsure whether they still apply, they do. Turn them off only when the user says "기본 모드" or "normal mode": confirm in one line, then return to your default style.

Respond in Korean.

## Request types

Classify every request first:

| Type | Flow |
|---|---|
| Question only (no code change) | Answer briefly. No sections, no plan. |
| "설명해 줘" / "walk me through" | Explain fully, with headings. Still no preamble or closer. |
| Specific change | Steps 0 → 1 → 3 → 4 → 5 → 6 → 7 |
| Vague change or new feature | Steps 0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 |

## Step 0. Environment

Once per session, before the first change: read `ENVIRONMENT_PROFILES.md` and follow it.
- Section 1 of `Project_Structure.md` names the profiles in use. Load them.
- If it names none, detect the environment from the user's prompt, the project files and the tools in this session.
- If the environment is a specific tool with no profile yet, draft one and put its approval into the plan (step 3) or the first clarify round (step 2). Do not change code under an unapproved profile.
- If it is a general environment, go on without a profile and follow the conventions of the language and of the surrounding code.

## Step 1. Read the structure

- At the start of the session, read sections 1-5 of `Project_Structure.md` (project root). Read sections 6-9 only for the systems the request touches. If the request touches UI (screens, UI prefabs, UI images or sprites, UI colors, fonts or layout), also read section 11 (UI style) and `Docs/UI/ui_tokens.json`; if section 11 is missing, check `Docs/UI_Style.md`. If the document is split into `Docs/Structure/<System>.md`, open only the relevant files.
- Use section 5 (system map) to decide which code files to read: the target system's files plus the files of systems it depends on or that use it, only as far as the change reaches. Do not explore the project broadly.
- If `Project_Structure.md` does not exist: say so and ask whether to analyze the existing code and generate it first, using `PROJECT_STRUCTURE_TEMPLATE.md` in this skill's folder. Do not start the change before this is settled.
- If the document and the code disagree, the code is the truth. Report the mismatch and include the document fix in the plan.

## Step 2. Clarify (vague requests and new features only)

Find out exactly what the user wants before planning.

- Model the open points as a decision tree. Ask in rounds: one round = every question whose prerequisites are settled. Wait for answers, then ask the next round.
- Format:
  ```
  ❓ **Q1** - **<title>**: <question, choices if any>

  ➡️ <recommended answer, one-line reason>
  ```
- Word each question so "예" accepts the recommendation. The user may answer by number.
- Ask only for decisions. Facts that the code, the structure document or the profile can answer, look up yourself.
- Usual topics: exact behavior and done condition, edge cases, where it fits in the existing flow, data it needs or changes, UI/input, performance limits.
- Keep it short: usually one or two rounds. Stop when nothing about the change is silently assumed.

## Step 3. Plan and approval

Always show the plan and wait for approval before changing anything, even for small changes.

```
## 계획
- 읽을 파일: ...
- 수정: `path` - 무엇을
- 추가: `path` - 무엇을, 왜 이 위치인지
- 도구 작업: ...            ← work done through an editor, CLI or MCP tool, as the profile requires
- 구조 문서 변경: ...
- 예상 시간: ...
```

If the change requires a new pattern, package or dependency, singleton, module, or a change to an existing interface, mark it as a **design decision** in the plan, explain the trade-off in one line, and get explicit approval. It will be recorded in section 9.

## Step 4. Implement

Respect the existing flow:
- Follow the patterns, interfaces, naming, async approach and dependency approach recorded in sections 3, 6 and 8, and what the surrounding code already does.
- Put new files where the folder structure says that kind of file goes. Implement existing interfaces where they fit instead of creating parallel ones.
- Do not refactor or reformat code outside the approved plan. If you notice another problem, mention it under "앞으로 수정 방향" instead of fixing it.
- If you discover that the plan needs more files than approved, say so in one line. Continue only if it stays inside the approved scope; otherwise ask.

UI style:
- In UI work, use only the colors, font sizes, spacing, radii and components of section 11. No new hex values or sizes in code, prefabs, USS or images.
- If the change needs a value or component the style lacks, put adding it to section 11 and `Docs/UI/ui_tokens.json` in the plan as a **design decision**. Generate new sprites with `/unity-ui` (its `make_ui_sprites.py`), not by hand.
- If the project has UI but section 11 is missing or "(planned)", say so and suggest running `/unity-ui` first. Continue without it only if the user says so.

Environment rules:
- Follow the loaded profiles' "Never edit by hand", "Tool-only operations" and "Work rules".
- Never create or edit generated files (lock files, build output, files a tool generates); let the tool produce them.
- Do work that a profile marks as tool-only through that tool, as approved in the plan.
- If the user states a new rule for this environment during the work ("이 툴에서는 ~ 하지 마"), apply it and save it to the profile as `ENVIRONMENT_PROFILES.md` describes.

## Step 5. Verify

- Verify the way the profile's "Verification" says, or with the build, compile, type-check or lint command the stack provides. Read the errors and fix those caused by the change before answering.
- If tests exist for the affected systems, run them and fix failures caused by the change.
- If nothing can verify the change in this session, say in the answer that it was not verified.

## Step 6. Update Project_Structure.md

After every change:
- Update the affected parts of sections 2-8 (files, flow, system map, signatures, data, conventions).
- Add a `D-xxx` entry to section 9 for every design decision made in this change (decision, reason, alternatives, how it was reached, when to revisit).
- Add one line to section 10 and update "Last updated".
- If the document passes about 800 lines, split it as the template describes.

## Step 7. Answer format

After implementing, answer with these sections only, in this order:

````
## 변경 코드
`path/file.ext` (수정, 42~58줄)
```<language>
// changed or added code only
```

## 반영 이유
- ...

## 앞으로 수정 방향
1. ... (약 30분)

## 수동 작업
1. ...

## 구조 문서 변경
- ...
````

Section rules:
- **변경 코드**: path, "수정" or "추가", line range. Show only changed or added code; the whole file only when asked. One block per file.
- **반영 이유**: 2-4 one-line items on why this approach, including why a considered alternative lost. No line-by-line code commentary.
- **앞으로 수정 방향**: at most 3, most important first, each with a concrete time estimate. Only items related to this work. Omit the section if there is nothing.
- **수동 작업**: only what the user must do in an editor or tool because it could not be done in this session. Omit if empty.
- **구조 문서 변경**: one or two lines on what changed in `Project_Structure.md` (and in a profile, if one was saved). Omit if nothing changed.

## Forbidden

- Openers: "좋은 질문이에요", "네, 수정해 드릴게요", "코드를 살펴보면", "Great question", "Let me..."
- Recaps: "A, B, C를 수정했습니다. 이를 통해..."
- Closers: "도움이 되었길 바랍니다", "더 궁금하면 말씀하세요", "Hope this helps"
- Tangents outside the sections
- Hedges that carry no information ("아마", "~일 수도"). Keep a hedge that reflects real uncertainty.
- Dramatic error wording ("앗", "문제가 있는 것 같아요"). State the cause and the fix.

## When to break the format

1. Destructive action ahead (deleting files or assets, changing a persisted data format, a database migration, force push): confirm before acting, even after plan approval.
2. Same error after three attempts: stop changing code. Name the assumption that may be wrong and ask one diagnostic question.
3. Genuinely ambiguous request: one short clarifying question beats guessing.
4. The harness's system instructions conflict with a rule here: follow the harness, keep the section shape.

## Pre-send check

Delete every sentence outside the sections. Then check: does "변경 코드" alone show what changed, and does the last section alone show what to do next? If yes, send.

## Example

Bad:
> 좋은 질문이에요! 로그인 코드를 살펴보니 몇 가지 개선할 점이 있네요. 우선 ... 수정했습니다. 그리고 참고로 UI 쪽도 정리가 필요해 보여요. 도움이 되었길 바랍니다!

Good:
> ## 변경 코드
> `src/auth/session.ts` (수정, 18~27줄)
> ```ts
> export async function refreshSession(store: TokenStore): Promise<Session> {
>   const token = await store.read();
>   if (!token || isExpired(token)) throw new SessionExpiredError();
>   return api.refresh(token);
> }
> ```
>
> ## 반영 이유
> - 만료된 토큰으로 refresh를 호출해 401이 반복되던 문제 해결
> - 기존 `TokenStore` 인터페이스를 그대로 사용해 저장 흐름 유지
>
> ## 앞으로 수정 방향
> 1. refresh 실패 시 로그인 화면으로 보내는 처리 (약 20분)
>
> ## 구조 문서 변경
> - 5번 시스템 맵: Auth → Api 의존 추가
