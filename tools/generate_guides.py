"""Generate blank visual guide PNGs for all 3 compliant input modes.

Outputs to both:
- inputs/guides/
- web/assets/guides/
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from geometry import (
    SQRT3,
    canonical_upright_triangle,
    draw_dashed_line,
    find_cjk_fonts,
)

ROOT = Path(__file__).resolve().parent.parent
OUT_DIRS = [ROOT / "inputs" / "guides", ROOT / "web" / "assets" / "guides"]


def _load_fonts():
    reg, bold = find_cjk_fonts()
    return (
        ImageFont.truetype(bold, 44) if bold else ImageFont.load_default(),
        ImageFont.truetype(bold, 30) if bold else ImageFont.load_default(),
        ImageFont.truetype(reg, 24) if reg else ImageFont.load_default(),
    )


def build_guide_parts() -> Image.Image:
    w, h = 3000, 1000
    img = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)
    f_title, f_sub, f_note = _load_fonts()

    panels = [
        ("尾巴 Tail (t)", "右側接身體", "#2563EB", "#EFF6FF"),
        ("身體 Body (b)", "左接尾巴／右接頭", "#EA580C", "#FFF7ED"),
        ("頭部 Head (h)", "左側接身體", "#16A34A", "#F0FDF4"),
    ]

    pw = w / 3
    for i, (title, sub, stroke_hex, fill_hex) in enumerate(panels):
        x0 = int(i * pw)
        if i > 0:
            draw_dashed_line(draw, (x0, 30), (x0, h - 30), (200, 200, 210, 255), width=4, dash=14, gap=10)

        tri = canonical_upright_triangle(pw, h, margin=60)
        shifted = [(p[0] + x0, p[1]) for p in tri]
        draw.polygon(shifted, fill=fill_hex, outline=stroke_hex, width=6)

        # Highlight 35%-65% seam zones on the active joining edges
        apex, bl, br = shifted
        def lerp(p, q, t):
            return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)

        if i in (0, 1):  # right edge joins next panel
            s0, s1 = lerp(apex, br, 0.35), lerp(apex, br, 0.72)
            draw.line([s0, s1], fill=(22, 163, 74, 255), width=14)
        if i in (1, 2):  # left edge joins previous panel
            s0, s1 = lerp(apex, bl, 0.35), lerp(apex, bl, 0.72)
            draw.line([s0, s1], fill=(22, 163, 74, 255), width=14)

        cx = x0 + pw / 2
        cy = (apex[1] + bl[1]) / 2 + 40
        draw.text((cx, cy - 28), title, fill=stroke_hex, font=f_title, anchor="mm")
        draw.text((cx, cy + 28), sub, fill=(85, 85, 95, 255), font=f_sub, anchor="mm")
        draw.text((cx, h - 34), "腳部/地面方向 ↓", fill=(120, 120, 130, 255), font=f_note, anchor="mm")

    return img


def build_guide_fan() -> Image.Image:
    w, h = 2400, 1200
    img = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)
    f_title, f_sub, f_note = _load_fonts()

    s = min(w / 2.2, h / 1.05)
    ox, oy = w / 2.0, h * 0.08
    tri_h = (SQRT3 / 2.0) * s
    o = (ox, oy)
    p0 = (ox - s, oy)
    p1 = (ox - 0.5 * s, oy + tri_h)
    p2 = (ox + 0.5 * s, oy + tri_h)
    p3 = (ox + s, oy)

    tris = [
        ((o, p0, p1), "尾巴\nTail", "#2563EB", "#EFF6FF"),
        ((o, p1, p2), "身體\nBody", "#EA580C", "#FFF7ED"),
        ((o, p2, p3), "頭部\nHead", "#16A34A", "#F0FDF4"),
    ]
    for pts, label, stroke_hex, fill_hex in tris:
        draw.polygon(pts, fill=fill_hex, outline=stroke_hex, width=5)
        cx = sum(p[0] for p in pts) / 3.0
        cy = sum(p[1] for p in pts) / 3.0 + 30
        draw.multiline_text((cx, cy), label, fill=stroke_hex, font=f_title, anchor="mm", align="center", spacing=10)

    # Fold seams
    draw_dashed_line(draw, o, p1, (22, 163, 74, 255), width=8, dash=18, gap=10)
    draw_dashed_line(draw, o, p2, (22, 163, 74, 255), width=8, dash=18, gap=10)

    draw.text((ox, oy - 36), "▲ 正四面體頂點 O（耳朵/背部方向）", fill=(55, 55, 65, 255), font=f_sub, anchor="mm")
    draw.text((ox, h - 55), "將完整動物橫跨這三格連續繪製（純白背景），系統會直接依此展開圖切割！", fill=(90, 90, 100, 255), font=f_note, anchor="mm")
    return img


def build_guide_sideview() -> Image.Image:
    w, h = 1600, 900
    img = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)
    f_title, f_sub, f_note = _load_fonts()

    # Animal framing zone
    left, top, right, bottom = 140, 160, 1460, 740
    bw = right - left
    zones = [
        (0.00, 0.34, "尾巴區 Tail\n(佔左側約 1/3)", "#2563EB", "#EFF6FF"),
        (0.34, 0.68, "身體區 Body\n(佔中間約 1/3)", "#EA580C", "#FFF7ED"),
        (0.68, 1.00, "頭部區 Head\n(佔右側約 1/3)", "#16A34A", "#F0FDF4"),
    ]
    for f0, f1, label, stroke_hex, fill_hex in zones:
        x0 = left + bw * f0
        x1 = left + bw * f1
        draw.rectangle([x0, top, x1, bottom], fill=fill_hex, outline=stroke_hex, width=4)
        draw.multiline_text(((x0 + x1) / 2, (top + bottom) / 2), label, fill=stroke_hex, font=f_sub, anchor="mm", align="center", spacing=12)

    draw.text((w / 2, 75), "側面圖規範 Side-View Guide（最簡單・通用 AI 生圖）", fill=(36, 36, 40, 255), font=f_title, anchor="mm")
    draw.text((w / 2, 122), "純白背景 #FFFFFF ・ 動物完整側面朝「右」→ ・ 無文字、無陰影、無草地", fill=(90, 90, 100, 255), font=f_note, anchor="mm")
    draw.text((w / 2, 815), "建議解析度 1600×900 或 16:9 橫圖，四肢站直、線條粗黑清晰，黑白影印也清楚！", fill=(90, 90, 100, 255), font=f_note, anchor="mm")
    return img


def main() -> None:
    for d in OUT_DIRS:
        d.mkdir(parents=True, exist_ok=True)

    guides = {
        "guide_parts.png": build_guide_parts(),
        "guide_fan.png": build_guide_fan(),
        "guide_sideview.png": build_guide_sideview(),
    }
    for name, im in guides.items():
        for d in OUT_DIRS:
            out = d / name
            im.save(out, "PNG")
        print(f"Generated {name} ({im.width}x{im.height})")


if __name__ == "__main__":
    main()
