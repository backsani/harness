"""UI style tokens and 9-slice sprite generator for the unity-ui skill.

Commands
  derive  4 palette colors -> full token JSON (roles, derived colors, WCAG AA fixes, base components)
  build   token JSON -> component PNGs, slices.json, ui_preview.png
  score   rank candidate 4-color palettes by how well they sit next to an existing game palette
  contrast  print the contrast table of a token JSON

Examples
  python make_ui_sprites.py derive "#F9ED69" "#F08A5D" "#B83B5E" "#6A2C70" --style illustration -o tokens.json
  python make_ui_sprites.py build tokens.json -o out/
  python make_ui_sprites.py score --game "#112233" "#445566" --candidate f9ed69f08a5db83b5e6a2c70 --candidate ...

Requires Pillow. Output is deterministic for the same input.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from typing import Iterable

from PIL import Image, ImageDraw, ImageFont

TOKEN_VERSION = 1
SUPERSAMPLE = 4

# ---------------------------------------------------------------- color math


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.strip().lstrip("#")
    if len(h) != 6:
        raise ValueError(f"not a 6-digit hex color: {h}")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def rgb_to_hex(c: Iterable[float]) -> str:
    r, g, b = (max(0, min(255, round(v))) for v in c)
    return f"#{r:02X}{g:02X}{b:02X}"


def mix(a: str, b: str, t: float) -> str:
    ca, cb = hex_to_rgb(a), hex_to_rgb(b)
    return rgb_to_hex(ca[i] + (cb[i] - ca[i]) * t for i in range(3))


def _lin(v: float) -> float:
    v /= 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def luminance(h: str) -> float:
    r, g, b = (_lin(v) for v in hex_to_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def to_lab(h: str) -> tuple[float, float, float]:
    r, g, b = (_lin(v) for v in hex_to_rgb(h))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t: float) -> float:
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116

    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def chroma(h: str) -> float:
    _, a, b = to_lab(h)
    return math.hypot(a, b)


def lightness(h: str) -> float:
    return to_lab(h)[0]


def delta_e(a: str, b: str) -> float:
    la, lb = to_lab(a), to_lab(b)
    return math.dist(la, lb)


def ensure_contrast(fg: str, bg: str, target: float) -> str:
    """Move fg toward black or white (whichever raises contrast) until target is met."""
    if contrast(fg, bg) >= target:
        return fg
    best = fg
    for extreme in ("#000000", "#FFFFFF"):
        for step in range(1, 21):
            cand = mix(fg, extreme, step / 20)
            if contrast(cand, bg) >= target:
                if contrast(best, bg) < target or delta_e(cand, fg) < delta_e(best, fg):
                    best = cand
                break
    if contrast(best, bg) < target:
        best = "#000000" if contrast("#000000", bg) >= contrast("#FFFFFF", bg) else "#FFFFFF"
    return best


def best_text_on(bg: str, tint: str) -> str:
    dark = mix("#111111", tint, 0.15)
    light = mix("#FFFFFF", tint, 0.06)
    start = dark if contrast(dark, bg) >= contrast(light, bg) else light
    return ensure_contrast(start, bg, 4.5)


# ---------------------------------------------------------------- derive


def assign_roles(colors: list[str]) -> dict[str, str]:
    by_light = sorted(colors, key=lightness)
    lightest, darkest = by_light[-1], by_light[0]
    background = lightest if lightness(lightest) >= 70 else darkest
    rest = [c for c in colors if c != background]
    if len(rest) < 3:  # duplicated colors
        rest = (rest * 3)[:3]
    # primary: saturated and clearly separated from the background
    primary = max(rest, key=lambda c: chroma(c) + 0.5 * abs(lightness(c) - lightness(background)))
    rest2 = [c for c in rest if c != primary] or [primary]
    accent = max(rest2, key=lambda c: delta_e(c, primary) + 0.3 * chroma(c))
    rest3 = [c for c in rest2 if c != accent] or [accent]
    secondary = rest3[0]
    return {"primary": primary, "secondary": secondary, "accent": accent, "background": background}


STATUS_BASE = {"success": "#3FA34D", "warning": "#E0A526", "error": "#D64545"}


def base_components(style: str) -> list[dict]:
    s = 16
    return [
        {"name": "panel", "w": 64, "h": 64, "slice": s, "shape": "rect", "fill": "surface", "border": "border", "shadow": True},
        {"name": "panel_alt", "w": 64, "h": 64, "slice": s, "shape": "rect", "fill": "surfaceAlt", "border": "border", "shadow": False},
        {"name": "button_normal", "w": 64, "h": 64, "slice": s, "shape": "rect", "fill": "primary", "border": "primaryBorder", "shadow": True},
        {"name": "button_hover", "w": 64, "h": 64, "slice": s, "shape": "rect", "fill": "primaryHover", "border": "primaryBorder", "shadow": True},
        {"name": "button_pressed", "w": 64, "h": 64, "slice": s, "shape": "rect", "fill": "primaryPressed", "border": "primaryBorder", "shadow": False, "offsetY": 2},
        {"name": "button_disabled", "w": 64, "h": 64, "slice": s, "shape": "rect", "fill": "disabled", "border": "border", "shadow": False},
        {"name": "button_secondary", "w": 64, "h": 64, "slice": s, "shape": "rect", "fill": "secondary", "border": "secondaryBorder", "shadow": True},
        {"name": "tab_active", "w": 64, "h": 64, "slice": s, "shape": "tab", "fill": "primary", "border": "primaryBorder", "shadow": False},
        {"name": "tab_inactive", "w": 64, "h": 64, "slice": s, "shape": "tab", "fill": "surfaceAlt", "border": "border", "shadow": False},
        {"name": "input", "w": 64, "h": 64, "slice": s, "shape": "rect", "fill": "inputFill", "border": "border", "shadow": False},
        {"name": "input_focus", "w": 64, "h": 64, "slice": s, "shape": "rect", "fill": "inputFill", "border": "accent", "shadow": False, "borderWidth": 2},
        {"name": "bar_bg", "w": 64, "h": 24, "slice": 10, "shape": "pill", "fill": "surfaceAlt", "border": "border", "shadow": False},
        {"name": "bar_fill", "w": 64, "h": 24, "slice": 10, "shape": "pill", "fill": "accent", "border": "accentBorder", "shadow": False},
        {"name": "checkbox_off", "w": 32, "h": 32, "slice": 0, "shape": "rect", "fill": "inputFill", "border": "border", "shadow": False, "radius": 6},
        {"name": "checkbox_on", "w": 32, "h": 32, "slice": 0, "shape": "check", "fill": "accent", "border": "accentBorder", "mark": "textOnAccent", "shadow": False, "radius": 6},
        {"name": "divider", "w": 64, "h": 4, "slice": 2, "shape": "line", "fill": "border"},
    ]


def derive(colors: list[str], style: str, roles: list[str] | None, name: str, url: str | None) -> dict:
    colors = [rgb_to_hex(hex_to_rgb(c)) for c in colors]
    if len(colors) != 4:
        raise SystemExit("derive needs exactly 4 colors")
    if roles:
        if sorted(roles) != sorted(["primary", "secondary", "accent", "background"]):
            raise SystemExit("--roles must be a permutation of primary,secondary,accent,background")
        role_map = dict(zip(roles, colors))
    else:
        role_map = assign_roles(colors)

    bg = role_map["background"]
    primary, secondary, accent = role_map["primary"], role_map["secondary"], role_map["accent"]
    dark_theme = lightness(bg) < 50
    toward = "#FFFFFF" if dark_theme else "#000000"

    c: dict[str, str] = dict(role_map)
    c["surface"] = mix(bg, primary, 0.06) if not dark_theme else mix(bg, "#FFFFFF", 0.06)
    c["surfaceAlt"] = mix(bg, primary, 0.14) if not dark_theme else mix(bg, "#FFFFFF", 0.12)
    c["inputFill"] = mix(bg, "#FFFFFF", 0.5) if not dark_theme else mix(bg, "#000000", 0.25)
    c["text"] = best_text_on(c["surface"], primary)
    c["text"] = ensure_contrast(c["text"], bg, 4.5)
    c["textMuted"] = ensure_contrast(mix(c["text"], bg, 0.35), c["surface"], 4.5)
    c["border"] = mix(bg, c["text"], 0.28)
    for role in ("primary", "secondary", "accent"):
        base = c[role]
        c[f"{role}Border"] = mix(base, toward if not dark_theme else "#000000", 0.3)
        c["textOn" + role[0].upper() + role[1:]] = best_text_on(base, base)
    # hover/pressed move away from the label color so the label never loses contrast
    on = c["textOnPrimary"]
    away, toward_label = ("#000000", "#FFFFFF") if lightness(on) > 50 else ("#FFFFFF", "#000000")
    c["primaryPressed"] = mix(primary, away, 0.15)
    hover = mix(primary, toward_label, 0.12)
    c["primaryHover"] = hover if contrast(on, hover) >= 3.0 else mix(primary, away, 0.07)
    c["disabled"] = mix(c["surfaceAlt"], c["text"], 0.12)
    c["textDisabled"] = ensure_contrast(mix(c["disabled"], c["text"], 0.45), c["disabled"], 3.0)
    for k, v in STATUS_BASE.items():
        c[k] = ensure_contrast(v, bg, 3.0)

    radius = 0 if style == "pixel" else 12
    return {
        "version": TOKEN_VERSION,
        "name": name,
        "source": {"url": url or "", "colors": colors},
        "style": style,
        "theme": "dark" if dark_theme else "light",
        "colors": c,
        "typography": {"font": "", "title": 48, "subtitle": 32, "body": 24, "caption": 18, "lineHeight": 1.3},
        "spacing": [4, 8, 12, 16, 24, 32, 48],
        "radius": radius,
        "borderWidth": 1,
        "shadow": {"offsetY": 0 if style == "pixel" else 2, "color": "#000000", "alpha": 0.0 if style == "pixel" else 0.30},
        "pixelShadow": style == "pixel",
        "components": base_components(style),
    }


# ---------------------------------------------------------------- contrast report

CONTRAST_PAIRS = [
    ("text", "background", 4.5),
    ("text", "surface", 4.5),
    ("text", "surfaceAlt", 4.5),
    ("text", "inputFill", 4.5),
    ("textMuted", "surface", 4.5),
    ("textOnPrimary", "primary", 4.5),
    ("textOnPrimary", "primaryHover", 3.0),
    ("textOnPrimary", "primaryPressed", 4.5),
    ("textOnSecondary", "secondary", 4.5),
    ("textOnAccent", "accent", 4.5),
    ("textDisabled", "disabled", 3.0),
    ("success", "background", 3.0),
    ("warning", "background", 3.0),
    ("error", "background", 3.0),
]


def contrast_rows(tokens: dict) -> list[tuple[str, str, float, float, bool]]:
    c = tokens["colors"]
    rows = []
    for fg, bg, target in CONTRAST_PAIRS:
        if fg in c and bg in c:
            r = contrast(c[fg], c[bg])
            rows.append((fg, bg, r, target, r >= target))
    return rows


def print_contrast(tokens: dict) -> bool:
    ok = True
    print(f"{'fg':<16}{'bg':<16}{'ratio':>7}  target  result")
    for fg, bg, r, t, passed in contrast_rows(tokens):
        ok &= passed
        print(f"{fg:<16}{bg:<16}{r:7.2f}  {t:>5.1f}  {'OK' if passed else 'FAIL'}")
    return ok


# ---------------------------------------------------------------- drawing


def rgba(h: str, a: float = 1.0) -> tuple[int, int, int, int]:
    r, g, b = hex_to_rgb(h)
    return r, g, b, round(255 * a)


def _shape_box(draw: ImageDraw.ImageDraw, shape: str, box, radius: int, fill, outline, width: int, pixel: bool):
    x0, y0, x1, y1 = box
    if shape == "line":
        draw.rectangle(box, fill=fill)
        return
    if shape == "pill":
        radius = (y1 - y0) // 2
    if pixel:
        # stepped corner: cut a 2-unit notch per corner instead of an arc
        notch = max(1, width) * (2 if radius == 0 else max(2, radius // 4))
        if shape == "tab":
            pts = [(x0 + notch, y0), (x1 - notch, y0), (x1, y0 + notch), (x1, y1), (x0, y1), (x0, y0 + notch)]
        else:
            pts = [(x0 + notch, y0), (x1 - notch, y0), (x1, y0 + notch), (x1, y1 - notch),
                   (x1 - notch, y1), (x0 + notch, y1), (x0, y1 - notch), (x0, y0 + notch)]
        draw.polygon(pts, fill=outline)
        inner = []
        for (px, py) in pts:
            dx = width if px < (x0 + x1) / 2 else -width
            dy = width if py < (y0 + y1) / 2 else -width
            inner.append((px + dx, py + dy))
        draw.polygon(inner, fill=fill)
        return
    if shape == "tab":
        draw.rounded_rectangle(box, radius=radius, fill=outline, corners=(True, True, False, False))
        ib = (x0 + width, y0 + width, x1 - width, y1)
        draw.rounded_rectangle(ib, radius=max(0, radius - width), fill=fill, corners=(True, True, False, False))
        return
    draw.rounded_rectangle(box, radius=radius, fill=outline)
    ib = (x0 + width, y0 + width, x1 - width, y1 - width)
    draw.rounded_rectangle(ib, radius=max(0, radius - width), fill=fill)


def render_component(comp: dict, tokens: dict) -> Image.Image:
    c = tokens["colors"]
    pixel = tokens["style"] == "pixel"
    k = 1 if pixel else SUPERSAMPLE
    w, h = comp["w"] * k, comp["h"] * k
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    fill = rgba(c[comp["fill"]])
    border_key = comp.get("border") or ""
    if border_key in c:
        outline = rgba(c[border_key])
    elif border_key.startswith("#"):
        outline = rgba(border_key)
    else:
        outline = fill
    bw = comp.get("borderWidth", tokens["borderWidth"]) * k
    radius = comp.get("radius", tokens["radius"]) * k
    shape = comp.get("shape", "rect")

    shadow = comp.get("shadow", False) and shape not in ("line",)
    sh = tokens["shadow"]
    sh_off = (2 if pixel else sh["offsetY"]) * k if shadow else 0
    # pressed state: shape drops by offsetY (where the shadow would be), so the label sinks
    top = comp.get("offsetY", 0) * k
    box = (0, top, w - 1, h - 1) if top else (0, 0, w - 1, h - 1 - sh_off)

    if shadow and sh_off:
        sbox = (box[0], box[1] + sh_off, box[2], box[3] + sh_off)
        if pixel:
            shadow_col = rgba(mix(c[comp["fill"]], "#000000", 0.45))
        else:
            shadow_col = rgba(sh["color"], sh["alpha"])
        _shape_box(draw, shape, sbox, radius, shadow_col, shadow_col, 0, pixel)

    _shape_box(draw, shape, box, radius, fill, outline, bw, pixel)

    if shape == "check":
        mark = rgba(c[comp.get("mark", "textOnAccent")])
        pts = [(w * 0.26, h * 0.52), (w * 0.43, h * 0.70), (w * 0.76, h * 0.32)]
        draw.line(pts, fill=mark, width=max(1, round(w * 0.11)), joint="curve")

    if k > 1:
        img = img.resize((comp["w"], comp["h"]), Image.LANCZOS)
    return img


def nine_slice(img: Image.Image, border: int, size: tuple[int, int]) -> Image.Image:
    if border <= 0:
        return img.resize(size, Image.NEAREST)
    w, h = img.size
    tw, th = size
    b = border
    bx, by = min(b, w // 2), min(b, h // 2)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    xs_src = [0, bx, w - bx, w]
    ys_src = [0, by, h - by, h]
    xs_dst = [0, bx, tw - bx, tw]
    ys_dst = [0, by, th - by, th]
    for i in range(3):
        for j in range(3):
            sw, shh = xs_src[i + 1] - xs_src[i], ys_src[j + 1] - ys_src[j]
            dw, dh = xs_dst[i + 1] - xs_dst[i], ys_dst[j + 1] - ys_dst[j]
            if sw <= 0 or shh <= 0 or dw <= 0 or dh <= 0:
                continue
            part = img.crop((xs_src[i], ys_src[j], xs_src[i + 1], ys_src[j + 1])).resize((dw, dh), Image.NEAREST)
            out.paste(part, (xs_dst[i], ys_dst[j]))
    return out


def _font(size: int):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def build_preview(tokens: dict, sprites: dict[str, Image.Image], comps: dict[str, dict]) -> Image.Image:
    c = tokens["colors"]
    W = 1200
    pad = 32
    bg = rgba(c["background"])
    img = Image.new("RGBA", (W, 1400), bg)
    d = ImageDraw.Draw(img)
    f_title, f_body, f_small = _font(30), _font(20), _font(15)
    y = pad
    d.text((pad, y), f"{tokens.get('name') or 'UI Style'}  ({tokens['style']}, {tokens['theme']})", font=f_title, fill=rgba(c["text"]))
    y += 44
    src = tokens.get("source", {})
    d.text((pad, y), "palette: " + " ".join(src.get("colors", [])) + ("   " + src["url"] if src.get("url") else ""), font=f_small, fill=rgba(c["textMuted"]))
    y += 34

    # swatches
    keys = [k for k in c.keys()]
    sw, gap = 132, 12
    per_row = (W - 2 * pad + gap) // (sw + gap)
    for idx, key in enumerate(keys):
        col, row = idx % per_row, idx // per_row
        x0, y0 = pad + col * (sw + gap), y + row * 92
        d.rectangle((x0, y0, x0 + sw, y0 + 48), fill=rgba(c[key]), outline=rgba(c["border"]))
        d.text((x0, y0 + 52), key, font=f_small, fill=rgba(c["text"]))
        d.text((x0, y0 + 70), c[key], font=f_small, fill=rgba(c["textMuted"]))
    y += ((len(keys) + per_row - 1) // per_row) * 92 + 16

    # panel with components
    panel_h = 460
    panel = nine_slice(sprites["panel"], comps["panel"]["slice"], (W - 2 * pad, panel_h)) if "panel" in sprites else None
    if panel:
        img.alpha_composite(panel, (pad, y))
    px, py = pad + 32, y + 28
    d.text((px, py), "Title 48 / Body 24", font=_font(tokens["typography"]["subtitle"]), fill=rgba(c["text"]))
    py += 52
    d.text((px, py), "Body text on surface - muted text below", font=_font(tokens["typography"]["body"] - 4), fill=rgba(c["text"]))
    d.text((px, py + 30), "Muted caption text", font=f_body, fill=rgba(c["textMuted"]))
    py += 76

    def btn(name: str, label: str, x: int, yy: int, text_key: str):
        if name not in sprites:
            return
        b = nine_slice(sprites[name], comps[name]["slice"], (200, 64))
        img.alpha_composite(b, (x, yy))
        tw = d.textlength(label, font=f_body)
        d.text((x + (200 - tw) / 2, yy + 18), label, font=f_body, fill=rgba(c[text_key]))

    bx = px
    for name, label, tk in [("button_normal", "Normal", "textOnPrimary"), ("button_hover", "Hover", "textOnPrimary"),
                            ("button_pressed", "Pressed", "textOnPrimary"), ("button_disabled", "Disabled", "textDisabled"),
                            ("button_secondary", "Secondary", "textOnSecondary")]:
        btn(name, label, bx, py, tk)
        bx += 212
        if bx + 200 > W - pad - 16:
            break
    py += 92
    tx = px
    for name, label, tk in [("tab_active", "Active", "textOnPrimary"), ("tab_inactive", "Tab", "text"), ("tab_inactive", "Tab", "text")]:
        if name in sprites:
            t = nine_slice(sprites[name], comps[name]["slice"], (150, 52))
            img.alpha_composite(t, (tx, py))
            tw = d.textlength(label, font=f_body)
            d.text((tx + (150 - tw) / 2, py + 14), label, font=f_body, fill=rgba(c[tk]))
        tx += 156
    if "divider" in sprites:
        img.alpha_composite(nine_slice(sprites["divider"], comps["divider"]["slice"], (W - 2 * pad - 64, 4)), (px, py + 52))
    py += 76
    if "input" in sprites:
        img.alpha_composite(nine_slice(sprites["input"], comps["input"]["slice"], (360, 56)), (px, py))
        d.text((px + 16, py + 16), "Input text", font=f_body, fill=rgba(c["text"]))
    if "input_focus" in sprites:
        img.alpha_composite(nine_slice(sprites["input_focus"], comps["input_focus"]["slice"], (360, 56)), (px + 380, py))
        d.text((px + 396, py + 16), "Focused", font=f_body, fill=rgba(c["text"]))
    if "checkbox_off" in sprites:
        img.alpha_composite(sprites["checkbox_off"], (px + 770, py + 12))
    if "checkbox_on" in sprites:
        img.alpha_composite(sprites["checkbox_on"], (px + 820, py + 12))
    py += 80
    if "bar_bg" in sprites:
        img.alpha_composite(nine_slice(sprites["bar_bg"], comps["bar_bg"]["slice"], (600, 24)), (px, py))
    if "bar_fill" in sprites:
        img.alpha_composite(nine_slice(sprites["bar_fill"], comps["bar_fill"]["slice"], (390, 24)), (px, py))
    for i, k in enumerate(("success", "warning", "error")):
        d.text((px + 640 + i * 130, py), k, font=f_body, fill=rgba(c[k]))
    y += panel_h + 24

    # contrast table
    d.text((pad, y), "WCAG AA contrast", font=f_body, fill=rgba(c["text"]))
    y += 30
    for fg, bgk, r, t, passed in contrast_rows(tokens):
        d.rectangle((pad, y, pad + 60, y + 22), fill=rgba(c[bgk]))
        d.text((pad + 8, y + 2), "Aa", font=f_small, fill=rgba(c[fg]))
        d.text((pad + 72, y + 2), f"{fg} on {bgk}: {r:.2f} (>= {t}) {'OK' if passed else 'FAIL'}", font=f_small,
               fill=rgba(c["text"] if passed else c["error"]))
        y += 26
    return img.crop((0, 0, W, y + pad))


def build(tokens_path: str, out_dir: str, preview_path: str | None) -> int:
    with open(tokens_path, encoding="utf-8") as fp:
        tokens = json.load(fp)
    os.makedirs(out_dir, exist_ok=True)
    sprites: dict[str, Image.Image] = {}
    comps: dict[str, dict] = {}
    slices = {}
    for comp in tokens["components"]:
        img = render_component(comp, tokens)
        path = os.path.join(out_dir, f"{comp['name']}.png")
        img.save(path)
        sprites[comp["name"]] = img
        comps[comp["name"]] = comp
        b = comp.get("slice", 0)
        if comp.get("shape") == "line":
            border = {"left": b, "right": b, "top": 0, "bottom": 0}
        else:
            border = {"left": b, "right": b, "top": b, "bottom": b}
        slices[comp["name"]] = {"file": f"{comp['name']}.png", "w": comp["w"], "h": comp["h"], "border": border}
    with open(os.path.join(out_dir, "slices.json"), "w", encoding="utf-8") as fp:
        json.dump({"style": tokens["style"], "filter": "point" if tokens["style"] == "pixel" else "bilinear",
                   "sprites": slices}, fp, indent=2)
    preview = build_preview(tokens, sprites, comps)
    preview_path = preview_path or os.path.join(out_dir, "ui_preview.png")
    preview.save(preview_path)
    ok = print_contrast(tokens)
    print(f"\nwrote {len(sprites)} sprites, slices.json -> {out_dir}")
    print(f"preview -> {preview_path}")
    return 0 if ok else 2


# ---------------------------------------------------------------- score


def parse_candidate(s: str) -> list[str]:
    s = s.strip().rstrip("/").split("/")[-1].replace("#", "").replace(" ", "").replace(",", "")
    if len(s) != 24:
        raise SystemExit(f"candidate must be 4 hex colors or a colorhunt palette id/url: {s}")
    return [f"#{s[i:i + 6].upper()}" for i in range(0, 24, 6)]


def score(game: list[str], candidates: list[str]) -> None:
    game = [rgb_to_hex(hex_to_rgb(g)) for g in game]
    g_light = sum(lightness(g) for g in game) / len(game)
    g_chroma = sum(chroma(g) for g in game) / len(game)
    rows = []
    for cand in candidates:
        cols = parse_candidate(cand)
        near = sum(min(delta_e(c, g) for g in game) for c in cols) / 4
        c_light = sum(lightness(c) for c in cols) / 4
        c_chroma = sum(chroma(c) for c in cols) / 4
        mood = abs(c_light - g_light) * 0.5 + abs(c_chroma - g_chroma) * 0.5
        rows.append((near + mood, near, mood, cols))
    rows.sort(key=lambda r: r[0])
    print("rank  score  nearest_dE  mood  colors   (lower is a better fit with the game palette)")
    for i, (s, near, mood, cols) in enumerate(rows, 1):
        print(f"{i:>4}  {s:5.1f}  {near:9.1f}  {mood:4.1f}  {' '.join(cols)}")


# ---------------------------------------------------------------- cli


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("derive")
    d.add_argument("colors", nargs="+", help="4 hex colors, or one colorhunt palette url/id")
    d.add_argument("--style", choices=["pixel", "illustration"], default="illustration")
    d.add_argument("--roles", help="comma list mapping the colors in order, e.g. background,primary,secondary,accent")
    d.add_argument("--name", default="")
    d.add_argument("--url", default=None)
    d.add_argument("-o", "--out", required=True)

    b = sub.add_parser("build")
    b.add_argument("tokens")
    b.add_argument("-o", "--out", required=True)
    b.add_argument("--preview", default=None)

    s = sub.add_parser("score")
    s.add_argument("--game", nargs="+", required=True, help="existing game palette hex colors")
    s.add_argument("--candidate", action="append", required=True, help="colorhunt url/id or 4 hex joined")

    c = sub.add_parser("contrast")
    c.add_argument("tokens")

    a = p.parse_args(argv)
    if a.cmd == "derive":
        colors = a.colors
        url = a.url
        if len(colors) == 1:
            if "colorhunt" in colors[0] and not url:
                url = colors[0]
            colors = parse_candidate(colors[0])
        roles = a.roles.split(",") if a.roles else None
        tokens = derive(colors, a.style, roles, a.name, url)
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fp:
            json.dump(tokens, fp, indent=2, ensure_ascii=False)
        print("roles:", {k: tokens["colors"][k] for k in ("primary", "secondary", "accent", "background")})
        ok = print_contrast(tokens)
        print(f"\ntokens -> {a.out}")
        return 0 if ok else 2
    if a.cmd == "build":
        return build(a.tokens, a.out, a.preview)
    if a.cmd == "score":
        score(a.game, a.candidate)
        return 0
    if a.cmd == "contrast":
        with open(a.tokens, encoding="utf-8") as fp:
            return 0 if print_contrast(json.load(fp)) else 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
