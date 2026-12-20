# Tistory editor HTML

Rules for the post body sent with `contentFormat: "html"`, so a generated post looks like one written in the Tistory editor. `style.md` of each blog says which of these the blog actually uses (indent, heading form, list form); this file says how to write each one.

## Text

- Paragraph: `<p data-ke-size="size16">text</p>`
- Paragraph with leading indent (blogs that start paragraphs with a space): `<p data-ke-size="size16">&nbsp;text</p>`
- Blank line between sections: `<p data-ke-size="size16">&nbsp;</p>`
- Bold inside text: `<b>…</b>`. Inline code has no editor form; write it as plain text unless `style.md` says otherwise.
- Escape `&`, `<`, `>` in all text (`&amp;` `&lt;` `&gt;`).

## Section headings

Use the form `style.md` records. The two editor forms:
- Bold paragraph: `<p data-ke-size="size16"><b>heading</b></p>`
- Heading tag: `<h2 data-ke-size="size26">heading</h2>`, `<h3 data-ke-size="size23">heading</h3>`, `<h4 data-ke-size="size20">heading</h4>`

## Lists

```html
<ul style="list-style-type: disc;" data-ke-list-type="disc">
<li>item</li>
</ul>
<ol style="list-style-type: decimal;" data-ke-list-type="decimal">
<li>item</li>
</ol>
```
Some blogs write lists as paragraphs starting with `&nbsp;- `. Follow `style.md`.

## Code block

```html
<pre id="code_<13-digit ms timestamp>" class="<lang>" data-ke-language="<lang>" data-ke-type="codeblock"><code>escaped code</code></pre>
```
- `<lang>`: `cpp`, `csharp`, `python`, `java`, `javascript`, `bash`, `sql`, `json`, `xml`, `plaintext`.
- Escape the code (`&lt;` for `<` and so on). Keep tabs and newlines as they are.
- Give each block a different id (add 1 to the timestamp per block).

## Quote

`<blockquote data-ke-style="style2">text</blockquote>`

## Images

1. `tistory_upload_image` with the local file path → returns `permanentReplacer` and `attachmentRef`.
2. Put the replacer at the image's place on its own line, wrapped as the editor does: `<p>[##_Image|…_##]</p>`.
3. Pass every `attachmentRef` in `attachments` of `tistory_publish_post`. A missing ref makes the image 404 later.
Never paste image URLs from `tistory_fetch_post`: they are signed and expire.

## Link card to one of the blog's own posts (OG card)

```html
<figure id="og_<13-digit ms timestamp>" contenteditable="false" data-ke-type="opengraph" data-ke-align="alignCenter" data-og-type="article" data-og-title="<title>" data-og-description="<first ~100 chars of the post>" data-og-host="<host>" data-og-source-url="<post url>" data-og-url="<post url>" data-og-image=""><a href="<post url>" target="_blank" rel="noopener" data-source-url="<post url>">
<div class="og-image" style="background-image: url();">&nbsp;</div>
<div class="og-text">
<p class="og-title" data-ke-size="size16"><title></p>
<p class="og-desc" data-ke-size="size16"><description></p>
<p class="og-host" data-ke-size="size16"><host></p>
</div>
</a></figure>
```
- Title and description come from `tistory_fetch_post` (`title`, `page.ogDescription`), escaped for attributes.
- Leave the image empty: post image URLs are signed and expire. If the card ever renders broken after publishing, fall back to a plain link paragraph: `<p data-ke-size="size16"><a href="<url>">title</a></p>`.

## Never

- Paste `contentHtml` from `tistory_fetch_post` back into a body (it carries skin markup and expiring URLs).
- Use Markdown syntax inside an HTML body.
