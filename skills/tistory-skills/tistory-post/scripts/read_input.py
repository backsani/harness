"""Extract a rough note (.docx or .txt) into structure-marked text and image files.

Usage: read_input.py <file.docx|file.txt> -o <outdir>
Exit codes: 0 ok, 1 read failure, 2 unsupported format.
Outputs: <outdir>/content.md, <outdir>/manifest.json, <outdir>/images/imgNN.<ext>
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import posixpath
import re
import shutil
import struct
import sys
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

EXIT_OK = 0
EXIT_READ_FAILED = 1
EXIT_UNSUPPORTED = 2

TXT_ENCODINGS = ("utf-8-sig", "cp949")

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "v": "urn:schemas-microsoft-com:vml",
    "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
}
W = "{%s}" % NS["w"]
R = "{%s}" % NS["r"]

MONO_FONTS = (
    "consolas", "courier", "d2coding", "cascadia", "menlo", "monaco", "lucida console",
    "source code", "fira code", "jetbrains mono", "nanumgothiccoding", "나눔고딕코딩", "monospace",
)
CODE_STYLE_HINTS = ("code", "코드", "html preformatted", "preformatted", "source")
EMU_PER_PX = 9525


@dataclass
class ImageRef:
    file: str          # images/imgNN.<ext>
    width: int
    height: int
    anchor: int        # index of the block it belongs to


@dataclass
class Block:
    kind: str          # heading | paragraph | list_item | code | image | table
    text: str = ""
    level: int = 0     # heading level or list depth
    ordered: bool = False
    lang: str = ""     # code language, if detectable
    image: ImageRef | None = None


@dataclass
class Document:
    source: str
    format: str                        # docx | txt
    encoding: str | None = None
    blocks: list[Block] = field(default_factory=list)
    images: list[ImageRef] = field(default_factory=list)


# ---------------------------------------------------------------- docx

def _read_xml(z: zipfile.ZipFile, name: str) -> ET.Element | None:
    try:
        return ET.fromstring(z.read(name))
    except KeyError:
        return None


def _load_styles(z: zipfile.ZipFile) -> dict[str, dict]:
    """styleId -> {name, heading_level, code, mono}"""
    out: dict[str, dict] = {}
    root = _read_xml(z, "word/styles.xml")
    if root is None:
        return out
    for st in root.findall("w:style", NS):
        sid = st.get(W + "styleId") or ""
        name_el = st.find("w:name", NS)
        name = (name_el.get(W + "val") if name_el is not None else sid) or sid
        low = name.lower()
        level = 0
        m = re.match(r"(heading|제목)\s*(\d)", low)
        if m:
            level = int(m.group(2))
        elif low in ("title", "제목"):
            level = 1
        else:
            ol = st.find("w:pPr/w:outlineLvl", NS)
            if ol is not None and (ol.get(W + "val") or "").isdigit() and int(ol.get(W + "val")) < 6:
                level = int(ol.get(W + "val")) + 1
        fonts = st.find("w:rPr/w:rFonts", NS)
        mono = fonts is not None and _is_mono(fonts)
        code = any(h in low for h in CODE_STYLE_HINTS)
        out[sid] = {"name": name, "heading_level": level, "code": code, "mono": mono}
    return out


def _load_numbering(z: zipfile.ZipFile) -> dict[tuple[str, str], bool]:
    """(numId, ilvl) -> ordered?"""
    out: dict[tuple[str, str], bool] = {}
    root = _read_xml(z, "word/numbering.xml")
    if root is None:
        return out
    abstract: dict[str, dict[str, str]] = {}
    for an in root.findall("w:abstractNum", NS):
        lv = {}
        for lvl in an.findall("w:lvl", NS):
            fmt = lvl.find("w:numFmt", NS)
            lv[lvl.get(W + "ilvl") or "0"] = fmt.get(W + "val") if fmt is not None else "bullet"
        abstract[an.get(W + "abstractNumId") or ""] = lv
    for num in root.findall("w:num", NS):
        aid = num.find("w:abstractNumId", NS)
        lv = abstract.get(aid.get(W + "val") if aid is not None else "", {})
        for ilvl, fmt in lv.items():
            out[(num.get(W + "numId") or "", ilvl)] = fmt not in ("bullet", "none")
    return out


def _load_rels(z: zipfile.ZipFile) -> dict[str, tuple[str, str]]:
    """rId -> (target, mode)"""
    out: dict[str, tuple[str, str]] = {}
    root = _read_xml(z, "word/_rels/document.xml.rels")
    if root is None:
        return out
    for rel in root.findall("pr:Relationship", NS):
        out[rel.get("Id") or ""] = (rel.get("Target") or "", rel.get("TargetMode") or "")
    return out


def _is_mono(fonts: ET.Element) -> bool:
    for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
        f = (fonts.get(W + attr) or "").lower()
        if f and any(m in f for m in MONO_FONTS):
            return True
    return False


def _on(el: ET.Element | None) -> bool:
    if el is None:
        return False
    return (el.get(W + "val") or "true").lower() not in ("0", "false", "off", "none")


class _DocxReader:
    def __init__(self, z: zipfile.ZipFile, out_dir: Path, doc: Document):
        self.z = z
        self.out_dir = out_dir
        self.doc = doc
        self.styles = _load_styles(z)
        self.numbering = _load_numbering(z)
        self.rels = _load_rels(z)
        self.media_map: dict[str, str] = {}

    # -- images
    def _save_image(self, rid: str, cx: int, cy: int) -> ImageRef | None:
        target, mode = self.rels.get(rid, ("", ""))
        if not target or mode == "External":
            return None
        name = posixpath.normpath(posixpath.join("word", target)) if not target.startswith("/") else target.lstrip("/")
        if name not in self.media_map:
            try:
                data = self.z.read(name)
            except KeyError:
                return None
            ext = posixpath.splitext(name)[1].lower() or ".bin"
            idx = len(self.media_map) + 1
            rel = f"images/img{idx:02d}{ext}"
            dest = self.out_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            self.media_map[name] = rel
        rel = self.media_map[name]
        w, h = (round(cx / EMU_PER_PX), round(cy / EMU_PER_PX)) if cx and cy else _image_size(self.out_dir / rel)
        return ImageRef(file=rel, width=w, height=h, anchor=-1)

    def _images_in(self, el: ET.Element) -> list[ImageRef]:
        found: list[ImageRef] = []
        for drawing in el.iter(W + "drawing"):
            ext = drawing.find(".//wp:extent", NS)
            cx = int(ext.get("cx", "0")) if ext is not None else 0
            cy = int(ext.get("cy", "0")) if ext is not None else 0
            blip = drawing.find(".//a:blip", NS)
            if blip is not None:
                img = self._save_image(blip.get(R + "embed") or "", cx, cy)
                if img:
                    found.append(img)
        for imd in el.iter("{%s}imagedata" % NS["v"]):
            img = self._save_image(imd.get(R + "id") or "", 0, 0)
            if img:
                found.append(img)
        return found

    # -- runs
    def _run_text(self, run: ET.Element) -> str:
        parts: list[str] = []
        for ch in run:
            tag = ch.tag
            if tag == W + "t":
                parts.append(ch.text or "")
            elif tag == W + "tab":
                parts.append("\t")
            elif tag in (W + "br", W + "cr"):
                parts.append("\n")
            elif tag == W + "noBreakHyphen":
                parts.append("-")
        return "".join(parts)

    def _paragraph(self, p: ET.Element) -> tuple[str, str, bool, dict]:
        """returns (markdown text, plain text, all-mono, info)"""
        ppr = p.find("w:pPr", NS)
        sid = ""
        if ppr is not None:
            ps = ppr.find("w:pStyle", NS)
            sid = ps.get(W + "val") if ps is not None else ""
        style = self.styles.get(sid, {})
        md: list[str] = []
        plain: list[str] = []
        mono_flags: list[bool] = []

        def handle_run(run: ET.Element, link: str | None = None) -> None:
            text = self._run_text(run)
            if not text:
                return
            rpr = run.find("w:rPr", NS)
            bold = rpr is not None and _on(rpr.find("w:b", NS))
            fonts = rpr.find("w:rFonts", NS) if rpr is not None else None
            rstyle = rpr.find("w:rStyle", NS) if rpr is not None else None
            rs = self.styles.get(rstyle.get(W + "val") if rstyle is not None else "", {})
            mono = (fonts is not None and _is_mono(fonts)) or rs.get("mono") or rs.get("code") or style.get("mono", False)
            if text.strip():
                mono_flags.append(bool(mono))
            plain.append(text)
            out = text
            if bold and text.strip():
                lead = text[: len(text) - len(text.lstrip())]
                trail = text[len(text.rstrip()):]
                out = f"{lead}**{text.strip()}**{trail}"
            if link:
                out = f"[{out}]({link})"
            md.append(out)

        for ch in p:
            if ch.tag == W + "r":
                handle_run(ch)
            elif ch.tag == W + "hyperlink":
                target = self.rels.get(ch.get(R + "id") or "", ("", ""))[0] or None
                for run in ch.findall("w:r", NS):
                    handle_run(run, target)
            elif ch.tag in (W + "ins", W + "smartTag", W + "sdt"):
                for run in ch.iter(W + "r"):
                    handle_run(run)
        text = re.sub(r"\*\*\*\*", "", "".join(md))
        all_mono = bool(mono_flags) and all(mono_flags)
        info = {"style": style, "numPr": ppr.find("w:numPr", NS) if ppr is not None else None}
        return text, "".join(plain), all_mono, info

    def _table(self, tbl: ET.Element) -> str:
        rows = []
        for tr in tbl.findall("w:tr", NS):
            cells = []
            for tc in tr.findall("w:tc", NS):
                cell = " ".join(self._paragraph(p)[0].strip() for p in tc.findall("w:p", NS)).strip()
                cells.append(cell.replace("|", "\\|"))
            rows.append("| " + " | ".join(cells) + " |")
        if len(rows) >= 1:
            ncol = rows[0].count(" | ") + 1
            rows.insert(1, "|" + "---|" * ncol)
        return "\n".join(rows)

    def run(self) -> None:
        root = _read_xml(self.z, "word/document.xml")
        if root is None:
            raise ValueError("word/document.xml 없음")
        body = root.find("w:body", NS)
        if body is None:
            return
        blocks = self.doc.blocks
        code_buf: list[str] = []

        def flush_code() -> None:
            if code_buf:
                blocks.append(Block(kind="code", text="\n".join(code_buf).rstrip("\n"), lang=_guess_lang("\n".join(code_buf))))
                code_buf.clear()

        for el in body:
            if el.tag == W + "tbl":
                flush_code()
                blocks.append(Block(kind="table", text=self._table(el)))
                for img in self._images_in(el):
                    img.anchor = len(blocks)
                    blocks.append(Block(kind="image", image=img))
                continue
            if el.tag != W + "p":
                continue
            md, plain, all_mono, info = self._paragraph(el)
            style = info["style"]
            is_code = style.get("code") or (all_mono and plain.strip() != "")
            images = self._images_in(el)
            if is_code and not images:
                code_buf.append(plain)
                continue
            if code_buf and plain.strip() == "" and not images:
                code_buf.append("")
                continue
            flush_code()
            if plain.strip():
                level = style.get("heading_level", 0)
                numpr = info["numPr"]
                if level:
                    blocks.append(Block(kind="heading", text=plain.strip(), level=min(level, 4)))
                elif numpr is not None:
                    ilvl_el = numpr.find("w:ilvl", NS)
                    num_el = numpr.find("w:numId", NS)
                    ilvl = ilvl_el.get(W + "val") if ilvl_el is not None else "0"
                    num_id = num_el.get(W + "val") if num_el is not None else ""
                    ordered = self.numbering.get((num_id, ilvl), False)
                    blocks.append(Block(kind="list_item", text=md.strip(), level=int(ilvl or 0), ordered=ordered))
                else:
                    blocks.append(Block(kind="paragraph", text=md.strip()))
            for img in images:
                img.anchor = len(blocks)
                blocks.append(Block(kind="image", image=img))
        flush_code()
        # trailing empty lines inside code blocks
        for b in blocks:
            if b.kind == "code":
                b.text = b.text.strip("\n")
        self.doc.images = [b.image for b in blocks if b.kind == "image" and b.image]


def read_docx(path: Path, out_dir: Path) -> Document:
    doc = Document(source=str(path), format="docx")
    with zipfile.ZipFile(path) as z:
        _DocxReader(z, out_dir, doc).run()
    return doc


# ---------------------------------------------------------------- txt

_LIST_RE = re.compile(r"^(\s*)([-*•·]|\d+[.)])\s+(.*)$")
_HEAD_RE = re.compile(r"^(#{1,4})\s+(.*)$")


def read_txt(path: Path) -> Document:
    raw = path.read_bytes()
    text = None
    used = None
    for enc in TXT_ENCODINGS:
        try:
            text = raw.decode(enc)
            used = enc
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError(f"인코딩을 판별하지 못함 (시도: {', '.join(TXT_ENCODINGS)})")
    doc = Document(source=str(path), format="txt", encoding=used)
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocks = doc.blocks
    para: list[str] = []

    def flush_para() -> None:
        if para:
            blocks.append(Block(kind="paragraph", text="\n".join(s.strip() for s in para).strip()))
            para.clear()

    i = 0
    while i < len(lines):
        line = lines[i]
        fence = re.match(r"^\s*(```|~~~)\s*([\w+#-]*)\s*$", line)
        if fence:
            flush_para()
            mark, lang = fence.group(1), fence.group(2)
            buf = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(mark):
                buf.append(lines[i])
                i += 1
            code = "\n".join(buf)
            blocks.append(Block(kind="code", text=code.strip("\n"), lang=lang or _guess_lang(code)))
            i += 1
            continue
        if _looks_like_code_line(line):
            # a run of 2+ code-looking lines (blank lines inside allowed) becomes a code block
            j = i
            while j < len(lines) and (
                _looks_like_code_line(lines[j])
                or (lines[j].strip() == "" and j + 1 < len(lines) and _looks_like_code_line(lines[j + 1]))
            ):
                j += 1
            if j - i >= 2:
                flush_para()
                code = _dedent("\n".join(lines[i:j]))
                blocks.append(Block(kind="code", text=code.strip("\n"), lang=_guess_lang(code)))
                i = j
                continue
        i += 1
        if not line.strip():
            flush_para()
            continue
        h = _HEAD_RE.match(line)
        if h:
            flush_para()
            blocks.append(Block(kind="heading", text=h.group(2).strip(), level=len(h.group(1))))
            continue
        m = _LIST_RE.match(line)
        if m:
            flush_para()
            indent = len(m.group(1).replace("\t", "    "))
            blocks.append(Block(kind="list_item", text=m.group(3).strip(), level=indent // 2, ordered=m.group(2)[0].isdigit()))
            continue
        para.append(line)
    flush_para()
    return doc


_CODE_TOKENS = re.compile(
    r"(;\s*$|^\s*[{}]\s*$|^\s*#include|^\s*(def|class|public|private|protected|static|return|using|import|for|while|if)\b.*[:({;]\s*$|\w+\s*\(.*\)\s*[{;]\s*$|^\s*//|^\s*/\*)"
)


def _looks_like_code_line(line: str) -> bool:
    if not line.strip():
        return False
    if line.startswith(("    ", "\t")) and not _LIST_RE.match(line):
        return True
    return bool(_CODE_TOKENS.search(line))


def _dedent(code: str) -> str:
    lines = code.split("\n")
    ind = [len(l) - len(l.lstrip()) for l in lines if l.strip()]
    cut = min(ind) if ind else 0
    return "\n".join(l[cut:] for l in lines)


def _guess_lang(code: str) -> str:
    if re.search(r"#include|std::|\bcout\b|\bcin\b|->|template\s*<|\b(vector|map|set|pair|queue|stack|unordered_map)\s*<|\w&\s+\w", code):
        return "cpp"
    if re.search(r"\busing\s+UnityEngine|\bnamespace\b.*\{|\bpublic\s+class\b|\bvoid\s+\w+\s*\(.*\)|\bvar\s+\w+\s*=", code):
        return "csharp"
    if re.search(r"^\s*def\s+\w+\(|^\s*import\s+\w+|print\(", code, re.M):
        return "python"
    if re.search(r"\bfunction\b|=>|console\.log|const\s+\w+\s*=", code):
        return "javascript"
    return ""


# ---------------------------------------------------------------- common

def _image_size(path: Path) -> tuple[int, int]:
    try:
        data = path.read_bytes()[:64 * 1024]
    except OSError:
        return 0, 0
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", data[6:10])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            seg = struct.unpack(">H", data[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + seg
    return 0, 0


def render(doc: Document) -> str:
    out: list[str] = []
    prev = ""
    for b in doc.blocks:
        if b.kind == "heading":
            chunk = "#" * b.level + " " + b.text
        elif b.kind == "paragraph":
            chunk = b.text
        elif b.kind == "list_item":
            chunk = "  " * b.level + ("1. " if b.ordered else "- ") + b.text
        elif b.kind == "code":
            chunk = f"```{b.lang}\n{b.text}\n```"
        elif b.kind == "image" and b.image:
            chunk = f"[[IMAGE:{posixpath.basename(b.image.file)}]]"
        elif b.kind == "table":
            chunk = b.text
        else:
            continue
        if out:
            out.append("\n" if (b.kind == "list_item" and prev == "list_item") else "\n\n")
        out.append(chunk)
        prev = b.kind
    return "".join(out) + "\n"


def write_outputs(doc: Document, text: str, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "content.md").write_text(text, encoding="utf-8")
    manifest = {
        "source": doc.source,
        "format": doc.format,
        "encoding": doc.encoding,
        "blocks": len(doc.blocks),
        "images": [asdict(i) for i in doc.images],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", type=Path)
    parser.add_argument("-o", "--out", type=Path, required=True)
    args = parser.parse_args(argv)
    src: Path = args.file
    out_dir: Path = args.out
    suffix = src.suffix.lower()
    if suffix not in (".docx", ".txt"):
        print(f"지원하지 않는 형식: {suffix or '(확장자 없음)'} (.docx, .txt만 가능)", file=sys.stderr)
        return EXIT_UNSUPPORTED
    if not src.is_file():
        print(f"파일 없음: {src}", file=sys.stderr)
        return EXIT_READ_FAILED
    img_dir = out_dir / "images"
    if img_dir.exists():
        shutil.rmtree(img_dir)
    try:
        doc = read_docx(src, out_dir) if suffix == ".docx" else read_txt(src)
    except (zipfile.BadZipFile, ET.ParseError, ValueError, OSError) as e:
        print(f"읽기 실패: {e}", file=sys.stderr)
        return EXIT_READ_FAILED
    text = render(doc)
    write_outputs(doc, text, out_dir)
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(text)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
