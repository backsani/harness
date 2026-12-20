---
name: structured-design
description: Design a new project's base structure in any environment: detect the tool, interview in rounds, write Project_Structure.md, build the skeleton. Invoke with /structured-design.
disable-model-invocation: true
---

# structured-design

Design the base structure of a project with the user, record it in `Project_Structure.md`, and build the skeleton. Feature implementation is out of scope; it belongs to `/structured-dev`.

This skill is environment-neutral. Everything that belongs to one tool or framework (where versions live, files never to edit by hand, work that must go through an editor or CLI, how to verify, which design topics matter) comes from an **environment profile**. `ENVIRONMENT_PROFILES.md` in this skill's folder explains how profiles are found, created and saved.

Respond in Korean. No preamble ("좋아요", "시작하겠습니다"), no recaps, no closers ("도움이 되었길"). Start with the content, end when it is done.

## Phases

0. Detect the environment
1. Explore
2. Interview
3. Confirm
4. Document
5. Build the skeleton
6. Hand off

Do not write any project file before the user confirms in phase 3. Saving an approved environment profile is the only exception.

## 0. Detect the environment

Read `ENVIRONMENT_PROFILES.md` now and follow it:
- Identify the environment from the user's prompt, the project files, and the tools available in this session.
- Load every matching profile.
- If the environment is a specific tool with no profile yet, draft one. Its approval question goes into the first interview round; do not open a separate round for it.
- If it is a general environment (plain language project, or work that exists only in the prompt), go on without a profile.

## 1. Explore

Read the project yourself before asking anything. Facts are your job, never the user's.

- Everything listed under "Facts to read" in the loaded profiles
- Without a profile: the dependency and build manifests of the stack (`package.json`, `pyproject.toml`, `*.csproj`, `go.mod`, `Cargo.toml`, `build.gradle` and the like), top-level folders, `README`
- `Project_Structure.md` at the project root: if it exists, ask whether to redesign from scratch or extend it
- If the project already has substantial code, say so and suggest `/structured-dev` (it can generate the document from existing code) before continuing
- The tools available in this session that can act on the environment (MCP servers, CLIs, build and test commands). Do not depend on any specific tool's names; use whatever exists.

Answers found here are settled facts: do not ask the user about them.

## 2. Interview

Interview the user until every branch of the design is decided.

### Method

- Model the design as a **decision tree**: every decision branches into the decisions that depend on it.
- The **frontier** is every decision whose prerequisites are already settled.
- Ask in **rounds**. One round = the whole frontier, then wait for the answers.
- A question that depends on another question still open in this round belongs to a later round.
- After each round, recompute the frontier from the answers and ask the next round.
- Ask only for **decisions**. If a question needs a fact from the project or environment, look it up yourself.
- Never answer a decision yourself. Put it to the user and wait.

### Question format

```
❓ **Q1** - **<question title>**: <question body, choices if any>

➡️ <your recommended answer, with a one-line reason>

---

❓ **Q2** - ...
```

- Number questions continuously across rounds (Q1, Q2, ... Q14, Q15).
- Word each question so "예" accepts your recommendation.
- The user may answer by number ("1 예, 2 두 번째, 3 아니요").
- If the user says "모르겠다": give 2-3 options with a one-line trade-off each, recommend one, and ask again.
- If a question can't be answered by talking (how something should look or feel), record it as an open question with a provisional default and move on.
- No cap on the number of questions. If the scope is clearly too large for one session, suggest splitting it.
- If the user says "마무리" or "이제 됐어": stop asking, record every unvisited branch as an open question with your recommended default, and go to phase 3.

### Topics (root branches of the tree)

Cover all of these, in the terms of the environment. Add every topic the loaded profiles list under "Design topics". Skip any that phase 1 already settled, and any that clearly do not apply (no UI in a CLI tool, for example).

1. Purpose, core flow (core loop, main user flow), target platforms or users, scale (prototype / small release / long-term operation)
2. Runtime, framework and version, and the major platform choices that come with them
3. Architecture pattern
4. Dependency management (direct references / singleton / service locator / DI container)
5. Entry point and composition (bootstrap, routing or navigation, module loading)
6. Data: static or config data, persisted data (format, location, encryption or security)
7. UI layer and UI architecture
8. Input and external interfaces (user input, API, CLI, events, integrations)
9. Async and concurrency
10. Folder structure, module or package split, namespaces
11. Coding conventions (naming, comment language, forbidden APIs or patterns)
12. Testing (none / unit / integration / end-to-end)
13. Build, run and verification: how a change is confirmed to work

Each answer opens deeper branches (e.g. "DI container" → "one root scope or one per feature?"). Follow them until nothing is silently assumed.

### Done

The interview is done when the frontier is empty: every branch visited, nothing left as an unstated assumption.

## 3. Confirm

Present the full design summary grouped by topic, plus open questions with their defaults. Ask the user to reply "확인" or to correct items. Apply corrections (ask follow-up rounds if a correction opens new branches) and present again. Proceed only after "확인".

## 4. Document

Read `PROJECT_STRUCTURE_TEMPLATE.md` in this skill's folder now, and create `Project_Structure.md` at the project root following it. If a loaded profile says where the document must not go (inside an engine's asset folder, for example), respect that.

- Fill every section from the confirmed design. Mark files and systems that don't exist yet as `(planned)`.
- Section 1 names the environment profiles in use, or "없음 (일반)".
- Section 5 (system map) must list, for each system, its files, the systems it depends on, and the systems that use it. This is what lets later work read only the related files.
- Section 9 (decision record): write one `D-xxx` entry per significant decision from the interview: the decision, the reason, the alternatives considered and why they lost, and how the conversation got there (which answers and constraints led to it). Record open questions here too, marked as provisional.
- Section 10: add the first entry ("초기 설계").
- Section 11 (UI style): write "(planned)" and suggest `/unity-ui` in the hand-off when the project has UI, "없음" when it has none. Do not pick colors or fonts in this skill.

## 5. Build the skeleton

Scope: structure only, no features.

- Folders as designed
- Module or package definitions with the designed references
- Interfaces (or the language's equivalent: protocols, abstract classes, type definitions) with full signatures
- Core class or module stubs: correct namespace, declarations, fields, signatures with empty bodies and a `TODO(<System>): ...` comment in the language's comment syntax
- Data definitions (schemas, config types, data asset classes)
- The entry point or bootstrap, if the design includes one
- Everything the loaded profiles list under "Skeleton"

Rules:
- Follow the profiles' "Never edit by hand", "Tool-only operations" and "Work rules".
- Never create or edit generated files (lock files, build output, files a tool generates); let the tool produce them.
- Do work that a profile marks as tool-only through that tool in this session. If the tool is unavailable, finish the code part and list those steps for the user in phase 6.
- After writing code, verify it the way the profile's "Verification" says, or with the build, compile, type-check or lint command the stack provides. Fix every error before moving on. If nothing can verify it, state that it was not verified.
- When done, update `Project_Structure.md`: remove `(planned)` from what now exists.

## 6. Hand off

Answer in this shape and nothing else:

```
## 생성 결과
<folder tree of what was created, short>

## 수동 작업          ← only if something could not be done with the tools in this session
1. ...

## 다음 단계
`/structured-dev`로 아래 순서로 구현을 추천합니다.
1. <first feature> (예상 시간)
2. ...
3. ...
```
