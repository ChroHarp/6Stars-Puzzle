"""Extract and rectify the authentic original Six-Star Sheep puzzle (尋找迷失的立體羊)
from the high-resolution photo inside DATA/尋找迷失的立體羊(高雄市勝利國小).pptx.

Rectifies all 12 triangles onto the exact mathematical C1(1) hexagram geometry,
cleans the blue cardstock grain into crisp dark-ink-on-white printable line art,
and outputs the full teacher/student package into web/assets/puzzles/original-sheep/.
"""

from __future__ import annotations

import json
import math
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from generate_template import A4_H, A4_W, REGISTRY_PATH, build_a4_worksheet
from geometry import (
    C1_1_CELLS,
    INNER_FOLD_SEGMENTS,
    OUTER_BOUNDARY_KEYS,
    ROLE_NAMES_ZH,
    SLIT_SEGMENT,
    Point,
    Tri,
    draw_dashed_line,
    find_cjk_fonts,
    hexagram_vertices,
    warp_triangle_to_canvas,
)

ROOT = Path(__file__).resolve().parent.parent
PPTX_PATH = ROOT / "DATA" / "尋找迷失的立體羊(高雄市勝利國小).pptx"
OUT_DIR = ROOT / "web" / "assets" / "puzzles" / "original-sheep"


def detect_blue_mask(rgb: Image.Image) -> Tuple[List[List[bool]], float, float]:
    w, h = rgb.size
    px = rgb.load()
    mask = [[False] * w for _ in range(h)]
    sx = sy = cnt = 0
    for y in range(h):
        row = mask[y]
        for x in range(w):
            r, g, b = px[x, y]
            # Blue cardstock has strong B > R; dark ink borders on cardstock also sit inside convex hull
            if (b - r > 22 and b > 95):
                row[x] = True
                sx += x
                sy += y
                cnt += 1
    return mask, sx / max(1, cnt), sy / max(1, cnt)


def line_intersect(p1: Point, p2: Point, p3: Point, p4: Point) -> Point:
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    x4, y4 = p4
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < 1e-8:
        return ((p1[0] + p3[0]) / 2, (p1[1] + p3[1]) / 2)
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
    return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))


def detect_star_vertices(rgb: Image.Image) -> Dict[str, Point]:
    """Detect all 13 vertices (O, V0..V5, T1..T6) of the blue hexagram in orig_rot90."""
    mask, cx, cy = detect_blue_mask(rgb)
    w, h = rgb.size

    # Collect boundary-ish extreme blue pixels for the 6 outer tips
    pts = [(x, y) for y in range(0, h, 2) for x in range(0, w, 2) if mask[y][x]]
    tip_angles = {
        "T1": -120,
        "T2": 180,
        "T3": 120,
        "T4": 60,
        "T5": 0,
        "T6": -60,
    }
    tips: Dict[str, Point] = {}
    for name, deg in tip_angles.items():
        rad = math.radians(deg)
        dx, dy = math.cos(rad), math.sin(rad)
        best = max(pts, key=lambda p: p[0] * dx + p[1] * dy)
        # Refine in full resolution around `best`
        local = []
        for y in range(max(0, best[1] - 12), min(h, best[1] + 13)):
            for x in range(max(0, best[0] - 12), min(w, best[0] + 13)):
                if mask[y][x]:
                    local.append((x, y))
        best_full = max(local, key=lambda p: p[0] * dx + p[1] * dy) if local else best
        tips[name] = (float(best_full[0]), float(best_full[1]))

    # Every inner hexagon vertex V_k is the intersection of two long straight star lines:
    # A regular hexagram is two overlapping equilateral triangles:
    #   Tri A (left-pointing):  T2, T6, T4
    #   Tri B (right-pointing): T5, T1, T3
    # Intersections:
    #   V0 = intersect(T1-T3? No: T6-T2 and T1-T5!)
    v: Dict[str, Point] = {
        "V0": line_intersect(tips["T6"], tips["T2"], tips["T1"], tips["T5"]),
        "V1": line_intersect(tips["T6"], tips["T2"], tips["T1"], tips["T3"]),
        "V2": line_intersect(tips["T2"], tips["T4"], tips["T1"], tips["T3"]),
        "V3": line_intersect(tips["T2"], tips["T4"], tips["T3"], tips["T5"]),
        "V4": line_intersect(tips["T4"], tips["T6"], tips["T3"], tips["T5"]),
        "V5": line_intersect(tips["T4"], tips["T6"], tips["T5"], tips["T1"]),
    }

    # Exact center O = average of opposing inner vertex midpoints
    ox = sum(v[k][0] for k in ("V0", "V1", "V2", "V3", "V4", "V5")) / 6.0
    oy = sum(v[k][1] for k in ("V0", "V1", "V2", "V3", "V4", "V5")) / 6.0

    verts: Dict[str, Point] = {"O": (ox, oy)}
    verts.update(v)
    verts.update(tips)
    return verts


def clean_triangle_cardstock_to_ink(img: Image.Image, local_s_tri: Tri) -> Image.Image:
    """Per-triangle adaptive cardstock cleanup: samples paper luminance strictly INSIDE
    the triangle polygon (ignoring white table paper or dark desk outside the star) so
    every single triangle — including shadowed O3 — normalizes to crisp ink on pure white!
    """
    rgb = img.convert("RGB")
    w, h = rgb.size
    r_data = rgb.getchannel("R").tobytes()
    g_data = rgb.getchannel("G").tobytes()
    b_data = rgb.getchannel("B").tobytes()

    # Build triangle interior mask (shrunk slightly from borders to avoid ink edges)
    cx = sum(p[0] for p in local_s_tri) / 3.0
    cy = sum(p[1] for p in local_s_tri) / 3.0
    shrunk = [(cx + (p[0] - cx) * 0.82, cy + (p[1] - cy) * 0.82) for p in local_s_tri]
    tmask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(tmask).polygon(shrunk, fill=255)
    m_data = tmask.tobytes()

    lums = [
        0.25 * r_data[i] + 0.45 * g_data[i] + 0.30 * b_data[i]
        for i in range(0, len(r_data), 5)
        if m_data[i] > 0
    ]
    lums.sort()
    paper_lum = lums[int(len(lums) * 0.72)] if lums else 155.0
    white_cut = max(86.0, paper_lum * 0.89)
    dark_cut = max(48.0, paper_lum * 0.56)

    out_r = bytearray(len(r_data))
    out_g = bytearray(len(r_data))
    out_b = bytearray(len(r_data))
    for i in range(len(r_data)):
        r, g, b = r_data[i], g_data[i], b_data[i]
        lum = 0.25 * r + 0.45 * g + 0.30 * b
        if lum >= white_cut:
            nr, ng, nb = 255, 255, 255
        elif lum <= dark_cut:
            nr, ng, nb = 42, 38, 36
        else:
            t = (lum - dark_cut) / max(1.0, white_cut - dark_cut)
            t_adj = t * t * (3.0 - 2.0 * t)
            nr = int(42 + (255 - 42) * t_adj)
            ng = int(38 + (255 - 38) * t_adj)
            nb = int(36 + (255 - 36) * t_adj)
        out_r[i] = nr
        out_g[i] = ng
        out_b[i] = nb

    res = Image.merge(
        "RGB",
        (
            Image.frombytes("L", img.size, bytes(out_r)),
            Image.frombytes("L", img.size, bytes(out_g)),
            Image.frombytes("L", img.size, bytes(out_b)),
        ),
    )
    return res.filter(ImageFilter.MedianFilter(3)).convert("RGBA")


def render_rectified_original_star(
    raw_photo: Image.Image,
    src_verts: Dict[str, Point],
    size: Tuple[int, int] = (1600, 1450),
    side: float = 410.0,
    center: Point | None = None,
    transparent_bg: bool = False,
    show_answer_key: bool = False,
    font_bold_path: str | None = None,
) -> Image.Image:
    if center is None:
        center = (size[0] / 2.0, size[1] / 2.0)

    bg = (255, 255, 255, 0) if transparent_bg else (255, 255, 255, 255)
    canvas = Image.new("RGBA", size, bg)
    dst_verts = hexagram_vertices(side, center)
    outer_poly = [dst_verts[k] for k in OUTER_BOUNDARY_KEYS]

    # Clean white base inside hexagram
    base = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(base).polygon(outer_poly, fill=(255, 255, 255, 255))
    canvas.alpha_composite(base)

    # Warp every non-blank triangle from the raw photo with per-triangle adaptive cleanup!
    for cell in C1_1_CELLS:
        if cell.role == "blank":
            continue
        s_tri: Tri = (src_verts[cell.verts[0]], src_verts[cell.verts[1]], src_verts[cell.verts[2]])
        d_tri: Tri = (dst_verts[cell.verts[0]], dst_verts[cell.verts[1]], dst_verts[cell.verts[2]])

        # Crop local bounding box of the source triangle (shrink slightly away from dark borders)
        min_x = max(0, int(min(p[0] for p in s_tri)) - 4)
        min_y = max(0, int(min(p[1] for p in s_tri)) - 4)
        max_x = min(raw_photo.width, int(max(p[0] for p in s_tri)) + 5)
        max_y = min(raw_photo.height, int(max(p[1] for p in s_tri)) + 5)
        local_s_tri: Tri = (
            (s_tri[0][0] - min_x, s_tri[0][1] - min_y),
            (s_tri[1][0] - min_x, s_tri[1][1] - min_y),
            (s_tri[2][0] - min_x, s_tri[2][1] - min_y),
        )
        patch = clean_triangle_cardstock_to_ink(raw_photo.crop((min_x, min_y, max_x, max_y)), local_s_tri)
        # Slight inset trims away old hand-cut black lines so vector lines stay crisp
        warp_triangle_to_canvas(canvas, patch, local_s_tri, d_tri, inset_px=3.0)

    overlay = Image.new("RGBA", size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    # Clean internal vector fold lines
    for a, b in INNER_FOLD_SEGMENTS:
        draw_dashed_line(
            odraw, dst_verts[a], dst_verts[b], (110, 110, 118, 220),
            width=max(2, int(side * 0.0055)), dash=11, gap=8
        )

    # Clean solid vector outer cut lines
    cut_w = max(3, int(side * 0.009))
    for i in range(len(OUTER_BOUNDARY_KEYS)):
        p0 = dst_verts[OUTER_BOUNDARY_KEYS[i]]
        p1 = dst_verts[OUTER_BOUNDARY_KEYS[(i + 1) % len(OUTER_BOUNDARY_KEYS)]]
        odraw.line([p0, p1], fill=(36, 36, 40, 255), width=cut_w, joint="curve")

    # Optional Teacher Answer Key overlay
    if show_answer_key:
        sol_colors = {
            "b": (234, 88, 12, 85),
            "h": (22, 163, 74, 85),
            "t": (37, 99, 235, 85),
        }
        sol_borders = {
            "b": (194, 65, 12, 240),
            "h": (21, 128, 61, 240),
            "t": (29, 78, 216, 240),
        }
        small_font = ImageFont.truetype(font_bold_path, int(side * 0.068)) if font_bold_path else ImageFont.load_default()
        for cell in C1_1_CELLS:
            if not cell.is_solution:
                continue
            pts = [dst_verts[k] for k in cell.verts]
            odraw.polygon(pts, fill=sol_colors[cell.role])
            for i in range(3):
                odraw.line([pts[i], pts[(i + 1) % 3]], fill=sol_borders[cell.role], width=max(5, int(side * 0.014)))
            cx = sum(p[0] for p in pts) / 3.0
            cy = sum(p[1] for p in pts) / 3.0
            text = f"{cell.label}\n{ROLE_NAMES_ZH[cell.role]}"
            bbox = odraw.multiline_textbbox((0, 0), text, font=small_font, align="center", spacing=4)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            odraw.rounded_rectangle(
                [cx - tw / 2 - 14, cy - th / 2 - 8, cx + tw / 2 + 14, cy + th / 2 + 8],
                radius=12, fill=(255, 255, 255, 235), outline=sol_borders[cell.role], width=3
            )
            odraw.multiline_text((cx, cy), text, fill=sol_borders[cell.role], font=small_font, anchor="mm", align="center", spacing=4)

    # Prominent red dashed slit + white pill badge
    slit_p0, slit_p1 = dst_verts[SLIT_SEGMENT[0]], dst_verts[SLIT_SEGMENT[1]]
    slit_w = max(5, int(side * 0.013))
    odraw.line([slit_p0, slit_p1], fill=(255, 255, 255, 220), width=slit_w + 4)
    draw_dashed_line(odraw, slit_p0, slit_p1, (220, 38, 38, 255), width=slit_w, dash=14, gap=8)

    slit_font = ImageFont.truetype(font_bold_path, max(18, int(side * 0.064))) if font_bold_path else ImageFont.load_default()
    label = "剪開缺口 ▼"
    lx, ly = slit_p0[0], slit_p0[1] - side * 0.165
    lb = odraw.textbbox((lx, ly), label, font=slit_font, anchor="mm")
    odraw.rounded_rectangle(
        [lb[0] - 12, lb[1] - 6, lb[2] + 12, lb[3] + 6],
        radius=12, fill=(255, 255, 255, 240), outline=(220, 38, 38, 220), width=2
    )
    odraw.text((lx, ly), label, fill=(220, 38, 38, 255), font=slit_font, anchor="mm")

    canvas.alpha_composite(overlay)
    return canvas


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    _, bold_path = find_cjk_fonts()

    # Load original high-res puzzle photo directly from PPTX
    with zipfile.ZipFile(PPTX_PATH) as z:
        raw_bytes = z.read("ppt/media/image10.jpg")

    from io import BytesIO
    photo = Image.open(BytesIO(raw_bytes)).convert("RGB").rotate(90, expand=True)

    # Save lightly cropped original photo reference as preview_source.png
    src_verts = detect_star_vertices(photo)
    print("Detected original star vertices:")
    for k in ("O", "V0", "V1", "T1", "T2", "T3", "T4", "T5", "T6"):
        print(f"  {k}: ({src_verts[k][0]:.1f}, {src_verts[k][1]:.1f})")

    # Crop nicely around the original star for preview_source.png
    xs = [src_verts[k][0] for k in ("T1", "T2", "T3", "T4", "T5", "T6")]
    ys = [src_verts[k][1] for k in ("T1", "T2", "T3", "T4", "T5", "T6")]
    pad = 40
    crop_box = (
        max(0, int(min(xs) - pad)),
        max(0, int(min(ys) - pad)),
        min(photo.width, int(max(xs) + pad)),
        min(photo.height, int(max(ys) + pad)),
    )
    photo.crop(crop_box).save(OUT_DIR / "preview_source.png", "PNG")

    # Star preview (pass raw photo so each triangle cleans its own local shadow!)
    star = render_rectified_original_star(
        photo, src_verts,
        size=(1600, 1450), side=410.0, center=(800.0, 745.0),
        transparent_bg=False, show_answer_key=False, font_bold_path=bold_path,
    )
    star.save(OUT_DIR / "puzzle_star.png", "PNG")

    # Teacher Answer Key
    ans = render_rectified_original_star(
        photo, src_verts,
        size=(1600, 1450), side=410.0, center=(800.0, 745.0),
        transparent_bg=False, show_answer_key=True, font_bold_path=bold_path,
    )
    ans.save(OUT_DIR / "answer_key.png", "PNG")

    # High-res A4 worksheet
    star_hi = render_rectified_original_star(
        photo, src_verts,
        size=(2200, 2000), side=565.0, center=(1100.0, 1020.0),
        transparent_bg=True, show_answer_key=False, font_bold_path=bold_path,
    )
    credit = "原作：秋山仁《IQ 遊戲大百科》｜理論：第 65 屆全國科展國小數學組第一名《尋找迷失的立體羊》（高雄市左營區勝利國小 蔡侑倫、顏嘉萱、黃詠諒、鍾明其；指導老師：侯淑芬、謝蕙春）"
    a4 = build_a4_worksheet(
        star_img=star_hi,
        name_zh="原始經典六角羊",
        name_en="Original Six-Star Sheep Puzzle",
        credit=credit,
        badge_text="原始經典版・C1(1) 唯一解",
    )
    a4.convert("RGB").save(OUT_DIR / "puzzle_a4.png", "PNG")
    a4.convert("RGB").save(OUT_DIR / "puzzle_a4.pdf", "PDF", resolution=300.0)

    # Register FIRST in web/data/puzzles.json
    entry = {
        "id": "original-sheep",
        "name": "原始經典六角羊",
        "enName": "Original Classic Sheep",
        "category": "經典原始",
        "mode": "original",
        "module": "C1(1)",
        "dif": 1.5,
        "difficultyLabel": "經典入門",
        "description": "忠實重製自《IQ 遊戲大百科》與第 65 屆全國科展國小組第一名《尋找迷失的立體羊》之原始六角羊拼圖！經幾何透視校正並轉為黑白清晰線稿，方便教室直接影印。",
        "author": "秋山仁／高雄市左營區勝利國小 蔡侑倫、顏嘉萱、黃詠諒、鍾明其（指導老師：侯淑芬、謝蕙春）",
        "credit": credit,
        "isOriginal": True,
        "assets": {
            "star": "assets/puzzles/original-sheep/puzzle_star.png",
            "a4Png": "assets/puzzles/original-sheep/puzzle_a4.png",
            "a4Pdf": "assets/puzzles/original-sheep/puzzle_a4.pdf",
            "answerKey": "assets/puzzles/original-sheep/answer_key.png",
            "source": "assets/puzzles/original-sheep/preview_source.png",
        },
    }

    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    if REGISTRY_PATH.exists():
        data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    else:
        data = {"puzzles": []}
    puzzles = [p for p in data.get("puzzles", []) if p.get("id") != "original-sheep"]
    puzzles.insert(0, entry)
    data["updatedAt"] = datetime.now().strftime("%Y-%m-%d")
    data["puzzles"] = puzzles
    REGISTRY_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"[OK] Extracted and packaged original-sheep into {OUT_DIR}")


if __name__ == "__main__":
    main()
