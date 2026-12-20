---
name: tistory-post
description: Turn a rough .docx or .txt note into a Tistory blog post written in that blog's own style, with factual corrections and useful additions, then publish it as private after approval. The first call for a blog analyzes its public posts and generates a dedicated skill (tistory-style-<blogid>); later calls delegate to it. Invoke with /tistory-post <file> [blog URL], or /tistory-post 재분석 [blog URL].
disable-model-invocation: true
---

# tistory-post

Entry point. Resolves the blog and the input file, makes sure the blog's dedicated style skill exists, then hands the work to it.

Respond in Korean. No preamble, no recaps, no closers. Questions to the user are short and numbered so they can answer "1 예".

`<skill dir>` below is the base directory this skill was loaded from (shown when the skill is invoked). `<skills root>` is `~/.claude/skills`.

## Arguments

`$ARGUMENTS`

| Form | Meaning |
|---|---|
| `<file> [blog URL]` | Write a post from the file. |
| `재분석 [blog URL]` | Regenerate the dedicated skill's `style.md` and `examples/` only. |
| (empty) | Ask for the file. |

The URL may be `https://<id>.tistory.com/...`, `<id>.tistory.com`, or just `<id>`. File paths may contain spaces; anything that is not a URL or `재분석` is the file.

## Step 1. Resolve the blog

1. URL given → host `<id>.tistory.com`, `<blogid>` = `<id>` (lowercase).
2. No URL → list `<skills root>/tistory-style-*/SKILL.md`.
   - One → use it (its `<blogid>` is the folder suffix).
   - Several → ask which (list blog titles from each `style.md` first line).
   - None → ask for the blog URL.

## Step 2. Resolve the input file (skip for `재분석`)

1. Only `.docx` and `.txt`. Anything else (including `.doc`, `.hwp`, `.pdf`): say it is unsupported and suggest saving as `.docx` from Word.
2. An existing path → use it.
3. A bare name (with or without extension) → search `~/Documents`, `~/Desktop`, `~/Downloads` (recursive, also OneDrive's Documents/Desktop if present) for `.docx`/`.txt` with that name. One match → use it. Several → list them numbered and ask. None → ask for the path.

## Step 3. Ensure the dedicated skill

Dedicated skill folder: `<skills root>/tistory-style-<blogid>/`.

**Generate** when its `SKILL.md` is missing, or the command is `재분석`:
1. Follow `<skill dir>/references/analysis.md` to analyze the blog.
2. Fill the placeholders of `<skill dir>/templates/style-skill/style.md.tmpl` and replace every `TODO(Generator)` line with the analysis results. Write it as `style.md`.
3. Write `examples/<type>.md` for each post type. With `재분석`, delete the old `examples/` first.
4. Fill `<skill dir>/templates/style-skill/SKILL.md.tmpl` (placeholders only; keep its text) and write it as `SKILL.md`. With `재분석`, keep the existing `SKILL.md` unless it is missing, but refresh its `{{reader_script}}`/`{{html_ref}}` paths if `<skill dir>` moved.
5. Check: no `{{` and no `TODO` remain in the written files; the `SKILL.md` frontmatter parses (`name: tistory-style-<blogid>`).
6. Show a short summary: sample count, post types found (one line each), 3-5 key style rules.

With `재분석`, stop here.

## Step 4. Delegate

1. Invoke the skill `tistory-style-<blogid>` with the Skill tool, args: `<absolute file path> <host>`.
2. If it is not available in this session (just generated, not listed yet), Read `<skills root>/tistory-style-<blogid>/SKILL.md` and follow it directly with the same inputs. Mention in one line that from the next session it is called as a skill.

## Errors

- A tistory tool reports an expired or missing session → run `tistory_session_init` with the host (Kakao login in the opened browser), then retry once.
- No tistory tools in this session → say the tistory MCP server is needed and stop.
