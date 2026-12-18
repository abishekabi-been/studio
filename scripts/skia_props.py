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
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        Path("/tmp/blender/4.2/datafiles/fonts/bfont.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    return None


def _load_pil_font(size: int):
    from PIL import ImageFont

    fp = _find_open_font()
    if fp:
        return ImageFont.truetype(fp, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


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


def render_goopie_face(
    out_path: str | Path,
    expression: str = "happy",
    blush: bool = True,
    freckles: bool = False,
    eye_color: tuple[int, int, int] = (24, 26, 34),
    brow_color: tuple[int, int, int] = (48, 30, 20),
) -> str:
    """Render a transparent-alpha Roblox UGC-style cartoon face decal (512x512)."""
    from PIL import Image, ImageDraw

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Soft pink blush cheeks
    if blush:
        d.ellipse([86, 265, 166, 305], fill=(255, 130, 145, 115))
        d.ellipse([346, 265, 426, 305], fill=(255, 130, 145, 115))
    if freckles:
        for fx, fy in [(112, 276), (132, 286), (148, 272), (364, 272), (380, 286), (400, 276)]:
            d.ellipse([fx - 4, fy - 4, fx + 4, fy + 4], fill=(175, 92, 58, 175))

    ec = (*eye_color, 255)
    bc = (*brow_color, 255)
    expr = (expression or "happy").lower()

    # Eyes
    if expr == "laugh":
        for cx in (176, 336):
            d.arc([cx - 34, 185, cx + 34, 245], start=195, end=345, fill=ec, width=12)
    elif expr == "shocked_o":
        for cx in (176, 336):
            d.ellipse([cx - 34, 176, cx + 34, 252], fill=(255, 255, 255, 255), outline=ec, width=8)
            d.ellipse([cx - 14, 198, cx + 14, 230], fill=ec)
            d.ellipse([cx - 8, 200, cx + 2, 210], fill=(255, 255, 255, 255))
    else:
        for cx in (176, 336):
            d.ellipse([cx - 26, 178, cx + 26, 246], fill=ec)
            d.ellipse([cx - 14, 188, cx + 2, 206], fill=(255, 255, 255, 255))
            d.ellipse([cx + 4, 220, cx + 14, 230], fill=(255, 255, 255, 220))

    # Eyebrows
    if expr in ("angry", "determined"):
        d.line([(136, 146), (216, 168)], fill=bc, width=13)
        d.line([(376, 146), (296, 168)], fill=bc, width=13)
    elif expr in ("worried", "frown"):
        d.line([(136, 168), (214, 148)], fill=bc, width=12)
        d.line([(376, 168), (298, 148)], fill=bc, width=12)
    elif expr == "smirk":
        d.arc([136, 142, 216, 176], start=195, end=345, fill=bc, width=11)
        d.line([(298, 148), (374, 160)], fill=bc, width=11)
    elif expr == "shocked_o":
        d.arc([134, 128, 218, 166], start=190, end=350, fill=bc, width=12)
        d.arc([294, 128, 378, 166], start=190, end=350, fill=bc, width=12)
    else:
        d.arc([136, 142, 216, 176], start=195, end=345, fill=bc, width=11)
        d.arc([296, 142, 376, 176], start=195, end=345, fill=bc, width=11)

    # Mouth
    if expr in ("happy", "laugh"):
        d.chord([196, 286, 316, 374], start=0, end=180, fill=(58, 18, 24, 255), outline=ec, width=8)
        d.chord([214, 290, 298, 326], start=0, end=180, fill=(255, 255, 255, 255))
        d.ellipse([228, 336, 284, 366], fill=(235, 95, 110, 255))
    elif expr == "smirk":
        d.arc([205, 288, 320, 344], start=15, end=155, fill=ec, width=11)
    elif expr == "shocked_o":
        d.ellipse([222, 292, 290, 368], fill=(42, 16, 22, 255), outline=ec, width=9)
    elif expr in ("frown", "worried"):
        d.arc([204, 312, 308, 370], start=200, end=340, fill=ec, width=12)
    elif expr == "angry":
        d.chord([198, 306, 314, 364], start=180, end=360, fill=(48, 16, 22, 255), outline=ec, width=8)
    elif expr == "determined":
        d.line([(212, 326), (302, 320)], fill=ec, width=12)
    else:
        d.arc([208, 292, 304, 348], start=15, end=165, fill=ec, width=11)

    img.save(str(out))
    return str(out)


def render_shirt_emblem(
    out_path: str | Path,
    emblem: str = "star",
    bg_color: tuple[int, int, int] = (34, 128, 238),
    fg_color: tuple[int, int, int] = (255, 225, 53),
    label: str = "",
) -> str:
    """Render a crisp chest shirt decal (star, lightning, heart, tie, or text)."""
    import math
    from PIL import Image, ImageDraw, ImageFont

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    S = 512
    img = Image.new("RGBA", (S, S), (*bg_color, 255))
    d = ImageDraw.Draw(img)

    # Subtle collar & pocket seam
    d.arc([168, -46, 344, 68], start=0, end=180, fill=(255, 255, 255, 220), width=14)
    cx, cy = 256, 248
    kind = (emblem or "star").lower()
    if kind == "star":
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            r = 122 if i % 2 == 0 else 52
            pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
        d.polygon(pts, fill=(*fg_color, 255), outline=(24, 28, 36, 255))
    elif kind == "lightning":
        pts = [(276, 118), (190, 254), (248, 254), (224, 382), (326, 226), (266, 226)]
        d.polygon(pts, fill=(*fg_color, 255), outline=(24, 28, 36, 255))
    elif kind == "tie":
        d.polygon([(232, 46), (280, 46), (272, 110), (294, 320), (256, 380), (218, 320), (240, 110)], fill=(*fg_color, 255))
    elif kind == "badge":
        d.ellipse([156, 148, 356, 348], fill=(*fg_color, 255), outline=(24, 28, 36, 255), width=10)
    if label:
        fnt = _load_pil_font(66)
        bb = d.textbbox((0, 0), label, font=fnt)
        d.text(((S - (bb[2] - bb[0])) // 2, 356), label, fill=(255, 255, 255, 255), font=fnt)

    img.save(str(out))
    return str(out)


def render_floating_pill(
    out_path: str | Path,
    text: str = "4,000,000",
    icon: str = "eye",
    style: str = "dark",
) -> str:
    """Render a transparent-alpha floating UI pill badge (e.g., 👁 4,000,000 or DAY 90)."""
    from PIL import Image, ImageDraw, ImageFont

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    W, H = 720, 200
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    is_yellow = style == "yellow"
    bg = (255, 212, 38, 255) if is_yellow else (22, 24, 32, 238)
    fg = (18, 20, 26, 255) if is_yellow else (255, 255, 255, 255)
    border = (18, 20, 26, 255) if is_yellow else (255, 255, 255, 55)

    d.rounded_rectangle([24, 24, W - 24, H - 24], radius=76, fill=bg, outline=border, width=8)

    tx = 64
    if icon == "eye":
        ex, ey = 104, H // 2
        d.ellipse([ex - 42, ey - 24, ex + 42, ey + 24], fill=fg)
        d.ellipse([ex - 16, ey - 16, ex + 16, ey + 16], fill=bg)
        d.ellipse([ex - 6, ey - 6, ex + 6, ey + 6], fill=fg)
        tx = 166
    elif icon == "heart":
        hx, hy = 104, H // 2
        d.ellipse([hx - 30, hy - 22, hx + 2, hy + 10], fill=(239, 68, 68, 255))
        d.ellipse([hx - 2, hy - 22, hx + 30, hy + 10], fill=(239, 68, 68, 255))
        d.polygon([(hx - 28, hy - 2), (hx + 28, hy - 2), (hx, hy + 32)], fill=(239, 68, 68, 255))
        tx = 160

    font_size = 74
    while font_size > 38:
        fnt = _load_pil_font(font_size)
        bb = d.textbbox((0, 0), text, font=fnt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        max_w = (W - 44) - (54 if icon == "none" else tx + 16)
        if tw <= max_w:
            break
        font_size -= 4
    if icon == "none":
        tx = (W - tw) // 2
    ty = (H - th) // 2 - bb[1]
    d.text((tx, ty), text, fill=fg, font=fnt)
    img.save(str(out))
    return str(out)


def render_speech_bubble(out_path: str | Path, text: str = "MAX!", tail: str = "bottom") -> str:
    """Render a crisp white rounded comic speech bubble with black border and pointer tail."""
    from PIL import Image, ImageDraw, ImageFont

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    W, H = 640, 320
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    body_bottom = 240 if tail == "bottom" else 296
    d.rounded_rectangle([24, 24, W - 24, body_bottom], radius=72, fill=(255, 255, 255, 255), outline=(17, 17, 17, 255), width=14)
    if tail == "bottom":
        d.polygon([(285, body_bottom - 10), (355, body_bottom - 10), (320, 304)], fill=(255, 255, 255, 255))
        d.line([(285, body_bottom - 4), (320, 304), (355, body_bottom - 4)], fill=(17, 17, 17, 255), width=14)

    font_size = 86
    while font_size > 40:
        fnt = _load_pil_font(font_size)
        bb = d.textbbox((0, 0), text, font=fnt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= W - 110:
            break
        font_size -= 4
    d.text(((W - tw) // 2, (body_bottom - 24 - th) // 2 + 18 - bb[1]), text, fill=(17, 17, 17, 255), font=fnt)
    img.save(str(out))
    return str(out)


def render_calendar_card(out_path: str | Path, header: str = "DAY", number: str = "90", crossed: bool = True) -> str:
    """Render a wall calendar card (e.g. DAY 90 with red X cross-out)."""
    from PIL import Image, ImageDraw, ImageFont

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    W, H = 512, 600
    img = Image.new("RGBA", (W, H), (246, 247, 250, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 150], fill=(224, 38, 38, 255))
    d.rectangle([0, 0, W - 1, H - 1], outline=(35, 38, 45, 255), width=10)

    f_hdr = _load_pil_font(78)
    f_num = _load_pil_font(240)
    bh = d.textbbox((0, 0), header, font=f_hdr)
    d.text(((W - (bh[2] - bh[0])) // 2, 34), header, fill=(255, 255, 255, 255), font=f_hdr)
    bn = d.textbbox((0, 0), number, font=f_num)
    d.text(((W - (bn[2] - bn[0])) // 2, 210), number, fill=(52, 56, 66, 255), font=f_num)

    if crossed:
        d.line([(64, 190), (W - 64, H - 54)], fill=(239, 68, 68, 230), width=26)
        d.line([(W - 64, 190), (64, H - 54)], fill=(239, 68, 68, 230), width=26)
    img.save(str(out))
    return str(out)


def render_gauge_board(out_path: str | Path, title: str = "HOUSE SIZE", value: float = 0.25, unit: str = "12 FT") -> str:
    """Render a physical gag meter / gauge board."""
    from PIL import Image, ImageDraw, ImageFont

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    W, H = 640, 420
    img = Image.new("RGBA", (W, H), (22, 28, 38, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, W - 10, H - 10], outline=(255, 212, 38, 255), width=10)

    f_t = _load_pil_font(54)
    f_u = _load_pil_font(86)
    d.text((40, 36), title, fill=(255, 255, 255, 255), font=f_t)
    d.rounded_rectangle([40, 130, W - 40, 210], radius=24, fill=(48, 54, 68, 255))
    fill_w = max(24, int((W - 88) * max(0.05, min(1.0, value))))
    bar_col = (239, 68, 68, 255) if value < 0.35 else (250, 204, 21, 255) if value < 0.7 else (34, 197, 94, 255)
    d.rounded_rectangle([44, 134, 44 + fill_w, 206], radius=20, fill=bar_col)
    d.text((40, 255), unit, fill=(255, 225, 53, 255), font=f_u)
    img.save(str(out))
    return str(out)


def render_particle_sprite(out_path: str | Path, kind: str = "sparkle") -> str:
    """Render transparent-alpha gag particle sprite (sparkle, confetti, stink, zzz)."""
    from PIL import Image, ImageDraw, ImageFont

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    S = 256
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = (kind or "sparkle").lower()
    if k == "sparkle":
        pts = [(128, 18), (154, 102), (238, 128), (154, 154), (128, 238), (102, 154), (18, 128), (102, 102)]
        d.polygon(pts, fill=(255, 235, 95, 255), outline=(255, 255, 220, 255))
    elif k == "confetti":
        colors = [(239, 68, 68, 255), (59, 130, 246, 255), (250, 204, 21, 255), (34, 197, 94, 255), (236, 72, 153, 255)]
        coords = [(32, 30, 74, 52), (160, 44, 206, 68), (82, 120, 128, 144), (170, 160, 214, 184), (44, 192, 92, 216)]
        for c, box in zip(colors, coords):
            d.rectangle(box, fill=c)
    elif k == "stink":
        for x0 in (68, 128, 188):
            pts = [(x0, 232), (x0 - 18, 178), (x0 + 18, 124), (x0 - 16, 72), (x0 + 12, 24)]
            d.line(pts, fill=(138, 215, 58, 235), width=16)
        for bx, by in [(54, 96), (196, 152), (112, 54)]:
            d.ellipse([bx - 8, by - 8, bx + 8, by + 8], fill=(24, 26, 28, 240))
    elif k == "zzz":
        fp = _find_open_font()
        fnt = ImageFont.truetype(fp, 86) if fp else ImageFont.load_default()
        d.text((28, 120), "Z", fill=(110, 195, 255, 255), font=fnt)
        d.text((96, 68), "z", fill=(160, 220, 255, 245), font=fnt)
        d.text((156, 22), "z", fill=(210, 240, 255, 230), font=fnt)
    img.save(str(out))
    return str(out)
