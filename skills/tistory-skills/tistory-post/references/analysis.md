# Blog analysis

Read by `tistory-post` step 3. Produces the data that fills `templates/style-skill/` and the `examples/` files. Tell the user in one line that analysis has started and roughly how long it takes (30-40 posts).

## 1. Blog facts

`tistory_fetch_meta` with the blog host. Keep: blog title, blogId, category tree (id, label, post count, parent). If it reports no session, run `tistory_session_init` with the host (the user logs in with Kakao in the opened browser), then retry.

## 2. Sample 30-40 public posts

- Budget: 35 posts. Give every category that has posts at least 1, then split the rest in proportion to post counts (a child category counts on its own; a parent counts only its direct posts).
- List posts per category with `tistory_search_posts` (`category: <id>`, `searchType: "content"`, a very common query such as `다` or `이`, `visibility: "public"`). If a query returns too few, try another common syllable, or a word every title in the category shares (e.g. `코딩테스트`). Last resort: post URLs are `https://<host>/<number>`; fetch numbers near the newest postId and keep the ones in the wanted category.
- Inside a category prefer the most recent posts, but include at least one older post when the category has more than 10, to see whether the style changed. If old and new differ, the recent style wins; note the change.
- Read each with `tistory_fetch_post`. Private and protected posts cannot be read this way; skip them.
- Read posts in parallel batches.

## 3. What to extract

Record concrete evidence (a short quote and the post URL) for every rule. Rules must be observed, not assumed.

**Voice**
- Sentence endings and register (e.g. `~다` plain declarative, `~습니다`, `~요`), person (`나`, `필자`, none)
- How posts open (problem first, "이번에는 ~를 알아볼 것이다", conclusion first "결론부터 말하자면") and close (summary, none, next-step line)
- Recurring phrases and connectives; how the writer asks questions to the reader ("그렇다면 ~일까?")
- Typical paragraph length

**Formatting** (map each to `tistory-html.md`)
- Paragraph indent (`&nbsp;` at paragraph start or not)
- Section heading form (bold paragraph vs `h2`/`h3`) and wording style (noun phrase, question)
- Lists: editor lists vs `&nbsp;- ` paragraphs
- Code blocks: language class, comment language and density (every line, per block), whether code comes before or after explanation
- Images: position (top of post, after explanation), captions
- Own-post link cards: when they are used and the sentence that introduces them
- Blank-line rhythm between sections

**Post types**
Group the sample into types by structure, not only by category (e.g. 코딩테스트 풀이, 개념 정리, 프로젝트 개발기, 오류 해결, 후기). For each type:
- Detection cues (words, presence of code, problem statement, project name)
- Section order with the exact heading wording used
- Opening and closing pattern
- Typical length
- Category it is filed under

**Metadata**
- Title patterns per type (e.g. `코딩테스트 : <문제명>`, `<주제>[<부제>]`, `<프로젝트> 만들기 : <기능>`)
- Tag count range and kinds (language, platform, topic, Korean/English mix)

## 4. Output

- Values for every placeholder in `templates/style-skill/*.tmpl`:
  - `{{blog_id}}`: subdomain of `<id>.tistory.com`
  - `{{blog_url}}`: `https://<host>`
  - `{{blog_title}}`: from fetch_meta
  - `{{analyzed_at}}`: today, `YYYY-MM-DD`
  - `{{sample_count}}`: posts actually read
  - `{{reader_script}}`: absolute path of `scripts/read_input.py` of the installed `tistory-post` skill, with forward slashes
  - `{{html_ref}}`: absolute path of `references/tistory-html.md` of the installed `tistory-post` skill, with forward slashes
- The filled body of `style.md` (all sections, rules with evidence).
- `examples/<type>.md` per type: 2-3 excerpts (opening, one middle section, closing) quoted as plain text, each with its URL. Keep each file under ~150 lines.
