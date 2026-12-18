#!/usr/bin/env python3
"""
Sharp 2D Skia texture generator (`scripts/skia_props.py`) for Blender 3D props:
  - Industrial plaques (`NO EXIT`, `DON'T ASK`)
  - Dual control-room monitor displays
  - Hazmat `OXYGEN` tank labels
  - Blueprint sheets
Falls back cleanly to Pillow if `skia-python` is unavailable.
"""

from pathlib import Path
from typing import Sequence


def _hex_to_rgba(hex_str: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def _find_open_font() -> str | None:
    candidates = [
        Path.home() / ".cache" / "autoshorts-fonts" / "cond.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    return None


def _draw_skia_plaque(text: str, bg_hex: str, fg_hex: str, border_hex: str, out_path: Path, w: int = 768, h: int = 384) -> bool:
    try:
        import skia
    except ImportError:
        return False

    surface = skia.Surface(w, h)
    canvas = surface.getCanvas()
    bg_rgba = _hex_to_rgba(bg_hex)
    fg_rgba = _hex_to_rgba(fg_hex)
    bd_rgba = _hex_to_rgba(border_hex)

    canvas.clear(skia.Color(*bg_rgba))

    border_paint = skia.Paint(
        Color=skia.Color(*bd_rgba),
        Style=skia.Paint.kStroke_Style,
        StrokeWidth=14,
        AntiAlias=True,
    )
    canvas.drawRoundRect(skia.Rect.MakeXYWH(16, 16, w - 32, h - 32), 20, 20, border_paint)

    font_path = _find_open_font()
    tf = skia.Typeface.MakeFromFile(font_path) if font_path else skia.Typeface(None, skia.FontStyle.Bold())
    font_size = 96 if len(text) <= 8 else (78 if len(text) <= 12 else 64)
    font = skia.Font(tf, font_size)
    text_paint = skia.Paint(Color=skia.Color(*fg_rgba), AntiAlias=True)

    bounds = skia.Rect()
    tw = font.measureText(text, paint=text_paint)
    _ = bounds
    x = max(32.0, (w - tw) / 2.0)
    y = h / 2.0 + font_size * 0.34
    canvas.drawString(text, x, y, font, text_paint)

    image = surface.makeImageSnapshot()
    image.save(str(out_path), skia.kPNG)
    return True


def _draw_pil_plaque(text: str, bg_hex: str, fg_hex: str, border_hex: str, out_path: Path, w: int = 768, h: int = 384) -> None:
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGBA", (w, h), _hex_to_rgba(bg_hex))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([16, 16, w - 16, h - 16], radius=20, outline=_hex_to_rgba(border_hex), width=12)
    font_path = _find_open_font()
    font = ImageFont.truetype(font_path, 80 if len(text) <= 8 else 60) if font_path else ImageFont.load_default()
    d.text((w // 2, h // 2), text, fill=_hex_to_rgba(fg_hex), font=font, anchor="mm")
    img.save(str(out_path))


def render_plaque(
    text: str,
    out_path: Path | str,
    bg_hex: str = "#1a1f28",
    fg_hex: str = "#ffd60a",
    border_hex: str = "#ff3b30",
    w: int = 768,
    h: int = 384,
) -> str:
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not _draw_skia_plaque(text, bg_hex, fg_hex, border_hex, out, w, h):
        _draw_pil_plaque(text, bg_hex, fg_hex, border_hex, out, w, h)
    return str(out)


def render_monitor_screen(
    title: str,
    lines: Sequence[str],
    out_path: Path | str,
    accent_hex: str = "#38bdf8",
    w: int = 768,
    h: int = 512,
) -> str:
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        import skia

        surface = skia.Surface(w, h)
        canvas = surface.getCanvas()
        canvas.clear(skia.Color(8, 16, 26, 255))
        acc = skia.Color(*_hex_to_rgba(accent_hex))

        grid_paint = skia.Paint(Color=skia.Color(24, 52, 74, 180), StrokeWidth=2)
        for gx in range(0, w, 48):
            canvas.drawLine(gx, 0, gx, h, grid_paint)
        for gy in range(0, h, 48):
            canvas.drawLine(0, gy, w, gy, grid_paint)

        hdr_paint = skia.Paint(Color=acc, AntiAlias=True)
        canvas.drawRect(skia.Rect.MakeXYWH(24, 24, w - 48, 72), hdr_paint)

        font_path = _find_open_font()
        tf = skia.Typeface.MakeFromFile(font_path) if font_path else skia.Typeface(None, skia.FontStyle.Bold())
        f_title = skia.Font(tf, 42)
        f_body = skia.Font(tf, 32)
        dark_p = skia.Paint(Color=skia.Color(8, 14, 22, 255), AntiAlias=True)
        light_p = skia.Paint(Color=skia.Color(235, 248, 255, 255), AntiAlias=True)
        canvas.drawString(title, 42, 74, f_title, dark_p)

        for idx, line in enumerate(lines[:6]):
            canvas.drawString(line, 42, 160 + idx * 54, f_body, light_p)

        surface.makeImageSnapshot().save(str(out), skia.kPNG)
        return str(out)
    except ImportError:
        from PIL import Image, ImageDraw, ImageFont

        img = Image.new("RGBA", (w, h), (8, 16, 26, 255))
        d = ImageDraw.Draw(img)
        d.rectangle([24, 24, w - 24, 96], fill=_hex_to_rgba(accent_hex))
        font_path = _find_open_font()
        f_t = ImageFont.truetype(font_path, 38) if font_path else ImageFont.load_default()
        f_b = ImageFont.truetype(font_path, 28) if font_path else ImageFont.load_default()
        d.text((42, 42), title, fill=(8, 14, 22, 255), font=f_t)
        for idx, line in enumerate(lines[:6]):
            d.text((42, 132 + idx * 52), line, fill=(235, 248, 255, 255), font=f_b)
        img.save(str(out))
        return str(out)


def render_oxygen_label(code: str = "OXYGEN", pct: str = "", out_path: Path | str = "/tmp/oxygen_lbl.png") -> str:
    label = f"{code} {pct}".strip() if pct else code
    return render_plaque(label, out_path, bg_hex="#0f3a5c", fg_hex="#ffffff", border_hex="#38bdf8", w=640, h=256)


def render_landscape_monitor(
    mode: str,
    header_text: str,
    out_path: Path | str,
    w: int = 768,
    h: int = 512,
) -> str:
    """Render a stylized wasteland or lush green valley display for Silo control-room monitors."""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    is_lush = mode == "lush"
    sky_top = (38, 132, 235, 255) if is_lush else (52, 56, 62, 255)
    hill_back = (44, 148, 56, 255) if is_lush else (78, 78, 82, 255)
    hill_front = (68, 188, 64, 255) if is_lush else (96, 94, 92, 255)
    hdr_col = (34, 197, 94, 255) if is_lush else (239, 68, 68, 255)

    try:
        import skia

        surface = skia.Surface(w, h)
        c = surface.getCanvas()
        c.clear(skia.Color(*sky_top))

        if is_lush:
            c.drawCircle(w * 0.78, h * 0.28, 42, skia.Paint(Color=skia.Color(255, 230, 100, 255), AntiAlias=True))

        c.drawOval(skia.Rect.MakeXYWH(-80, h * 0.45, w * 0.8, h * 0.7), skia.Paint(Color=skia.Color(*hill_back), AntiAlias=True))
        c.drawOval(skia.Rect.MakeXYWH(w * 0.25, h * 0.50, w * 0.85, h * 0.7), skia.Paint(Color=skia.Color(*hill_front), AntiAlias=True))

        if not is_lush:
            tree_p = skia.Paint(Color=skia.Color(35, 36, 40, 255), StrokeWidth=8, AntiAlias=True)
            c.drawLine(w * 0.28, h * 0.72, w * 0.28, h * 0.42, tree_p)
            c.drawLine(w * 0.28, h * 0.52, w * 0.20, h * 0.40, tree_p)
            c.drawLine(w * 0.28, h * 0.54, w * 0.36, h * 0.44, tree_p)

        c.drawRect(skia.Rect.MakeXYWH(18, 18, w - 36, 56), skia.Paint(Color=skia.Color(*hdr_col), AntiAlias=True))
        font_path = _find_open_font()
        tf = skia.Typeface.MakeFromFile(font_path) if font_path else skia.Typeface(None, skia.FontStyle.Bold())
        f_hdr = skia.Font(tf, 34)
        c.drawString(header_text, 34, 58, f_hdr, skia.Paint(Color=skia.Color(10, 14, 18, 255), AntiAlias=True))

        surface.makeImageSnapshot().save(str(out), skia.kPNG)
        return str(out)
    except ImportError:
        from PIL import Image, ImageDraw, ImageFont

        img = Image.new("RGBA", (w, h), sky_top)
        d = ImageDraw.Draw(img)
        if is_lush:
            d.ellipse([w * 0.72, h * 0.18, w * 0.84, h * 0.36], fill=(255, 230, 100, 255))
        d.ellipse([-80, h * 0.45, w * 0.72, h * 1.15], fill=hill_back)
        d.ellipse([w * 0.25, h * 0.50, w * 1.1, h * 1.2], fill=hill_front)
        d.rectangle([18, 18, w - 18, 74], fill=hdr_col)
        font_path = _find_open_font()
        f_h = ImageFont.truetype(font_path, 32) if font_path else ImageFont.load_default()
        d.text((34, 30), header_text, fill=(10, 14, 18, 255), font=f_h)
        img.save(str(out))
        return str(out)
