# Environment profiles

A profile holds everything that is true for **every** project in one work environment (a game engine, an editor-driven framework, a tool with generated files or its own build step). Project-specific decisions never go into a profile; they go into `Project_Structure.md`.

Profiles are files named `environments/<id>.md`, with a short lowercase id (`unity`, `unreal`, `godot`, `nextjs`, `flutter`, ...).

## Where profiles live

Look in these places, in this order:
1. `environments/` in this skill's folder
2. `Docs/Environments/` at the project root (profiles saved there when the skill folder could not be written)

## Detecting the environment

Decide in this order and stop at the first clear answer:
1. Section 1 of `Project_Structure.md` names the profiles in use.
2. The user's prompt names the tool or framework.
3. The project files match a profile's "Detection" signals.
4. The tools available in this session point to an environment (a Unity MCP server, for example). This is a supporting signal only, never proof on its own.

A project can use several environments (a game client in an engine plus a web backend). Load every profile that applies; each one governs its own part of the project. Record which part uses which profile in section 1 of `Project_Structure.md`.

## When no profile matches

**General environment**: a plain language project with standard tooling, or work that exists only in the prompt. No profile is needed. Follow the skill's general rules and the conventions of the language and of the surrounding code. Section 1 says "환경 프로필: 없음 (일반)".

**Specific tool**: an environment with any of these needs a profile:
- files that must never be edited by hand (generated, serialized, binary)
- work that must go through an editor, CLI or MCP tool
- its own build or verification step
- design topics of its own

Create the profile:
1. Draft it from what you know and what the project shows. Look up version-specific rules (web search, the tool's docs) instead of guessing.
2. Fill every section of the format below. Write `-` for a section that does not apply.
3. Ask the user to approve it as one question in the current question round, using the skill's ❓ format, worded so "예" approves. Show a short summary of the rules, not the whole file.
4. After approval, save it (see Saving). Apply corrections first if the user gives any.

## Saving

- Write `environments/<id>.md` in this skill's folder.
- Write the same file into the sibling skill's `environments/` folder too (`structured-design` ↔ `structured-dev`) if that folder exists next to this skill's folder, so both skills share the profile.
- If the skill folder cannot be written (an installed read-only copy, no access to it), save the file to `Docs/Environments/<id>.md` at the project root instead, and tell the user in one line to copy it into the `environments/` folders of the skill repository.
- When the user states or corrects a rule for the environment during work, update the profile the same way and say so in one line.
- Never save without the user's approval.

## Profile format

```markdown
# <Environment name>

- id: <id>
- 적용 버전: <versions the rules were checked against, or "-">

## Detection
- files, folders or tools that identify this environment

## Facts to read
- where the version, dependencies and settings live, and what to note from each

## Design topics
- environment-specific branches for the design interview, and what the general topics become in this environment

## Structure terms
- how the structure document's general terms map here (module = ..., data asset = ..., entry point = ...)
- where `Project_Structure.md` and `Docs/` may and may not go

## Never edit by hand
- files to never create or edit directly, and why

## Tool-only operations
- work that must go through an editor, CLI or MCP tool, and with which kind of tool
- what to do when that tool is unavailable

## Work rules
- conventions every change in this environment follows

## Verification
- how to build, compile or test, and where to read errors
- what to say when verification is unavailable

## Skeleton
- extra items the design skill builds for this environment
```
