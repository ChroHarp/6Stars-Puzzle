"""Core geometry, C1(1) layout, and affine triangle texture warping for
Six-Star Animal Origami Puzzles (六角星立體動物拼圖).

Based on the 65th Taiwan National Science Fair Elementary Math 1st-place work:
《尋找迷失的立體羊－解構六角星拼圖之研究》.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageChops, ImageDraw, ImageOps

SQRT3 = math.sqrt(3.0)
Point = Tuple[float, float]
Tri = Tuple[Point, Point, Point]


@dataclass(frozen=True)
class CellSpec:
    cell_id: str        # e.g. "I1", "O5"
    label: str          # e.g. "內①", "外5"
    role: str           # "h", "b", "t", or "blank"
    is_solution: bool   # True for the 3 C1(1) solution cells
    verts: Tuple[str, str, str]  # (Apex, BaseLeft, BaseRight) vertex names


# Classic C1(1) unique-solution layout (PDF p.14 圖19 & p.16 圖22):
# Exact counts: 3 heads (h), 5 bodies (b), 3 tails (t), 1 blank.
# Solution P1 fold orientation check (upright tetrahedron, apex O at top):
#   I3(from O4 Tail) -> I1(Body) -> I2(from O5 Head)
#   All three preserve handedness (no mirroring).
C1_1_CELLS: List[CellSpec] = [
    # Inner ring (6 triangles around O)
    CellSpec("I1", "內①", "b", True,  ("O",  "V0", "V1")),
    CellSpec("I2", "內②", "b", False, ("V2", "O",  "V1")),
    CellSpec("I3", "內③", "b", False, ("V3", "V2", "O")),
    CellSpec("I4", "內④", "t", False, ("V3", "O",  "V4")),
    CellSpec("I5", "內⑤", "b", False, ("V4", "V5", "O")),
    CellSpec("I6", "內⑥", "h", False, ("V0", "O",  "V5")),
    # Outer ring (6 star tips)
    CellSpec("O1", "外1",  "blank", False, ("V0", "V1", "T1")),
    CellSpec("O2", "外2",  "t", False, ("T2", "V2", "V1")),
    CellSpec("O3", "外3",  "h", False, ("V2", "T3", "V3")),
    CellSpec("O4", "外4",  "t", True,  ("T4", "V4", "V3")),
    CellSpec("O5", "外5",  "h", True,  ("T5", "V5", "V4")),
    CellSpec("O6", "外6",  "b", False, ("T6", "V0", "V5")),
]

ROLE_NAMES_ZH = {
    "h": "頭部",
    "b": "身體",
    "t": "尾巴",
    "blank": "空白",
}

OUTER_BOUNDARY_KEYS = [
    "V0", "T1", "V1", "T2", "V2", "T3", "V3", "T4", "V4", "T5", "V5", "T6"
]

INNER_HEX_KEYS = ["V0", "V1", "V2", "V3", "V4", "V5"]

# Internal fold lines (exclude the slit edge O-V0 which is drawn separately as a cut line)
INNER_FOLD_SEGMENTS: List[Tuple[str, str]] = [
    ("V0", "V1"), ("V1", "V2"), ("V2", "V3"), ("V3", "V4"), ("V4", "V5"), ("V5", "V0"),
    ("O", "V1"), ("O", "V2"), ("O", "V3"), ("O", "V4"), ("O", "V5"),
]

SLIT_SEGMENT = ("V0", "O")


def hexagram_vertices(side: float, center: Point = (0.0, 0.0)) -> Dict[str, Point]:
    """Return exact vertex coordinates for a regular hexagram of side length `side`."""
    cx, cy = center
    h = (SQRT3 / 2.0) * side
    s = side
    return {
        "O":  (cx, cy),
        # Inner hexagon (radius = s)
        "V0": (cx, cy - s),
        "V1": (cx - h, cy - 0.5 * s),
        "V2": (cx - h, cy + 0.5 * s),
        "V3": (cx, cy + s),
        "V4": (cx + h, cy + 0.5 * s),
        "V5": (cx + h, cy - 0.5 * s),
        # Outer star tips
        "T1": (cx - h, cy - 1.5 * s),
        "T2": (cx - 2.0 * h, cy),
        "T3": (cx - h, cy + 1.5 * s),
        "T4": (cx + h, cy + 1.5 * s),
        "T5": (cx + 2.0 * h, cy),
        "T6": (cx + h, cy - 1.5 * s),
    }


def _solve_affine_inverse(src: Tri, dst: Tri) -> Tuple[float, float, float, float, float, float]:
    """Compute Pillow AFFINE coefficients (a, b, c, d, e, f) mapping dst -> src.

    sx = a*dx + b*dy + c
    sy = d*dx + e*dy + f
    """
    (x0, y0), (x1, y1), (x2, y2) = dst
    (u0, v0), (u1, v1), (u2, v2) = src

    det = (x0 - x2) * (y1 - y2) - (x1 - x2) * (y0 - y2)
    if abs(det) < 1e-10:
        raise ValueError(f"Degenerate destination triangle: {dst}")

    def solve_for(val0: float, val1: float, val2: float) -> Tuple[float, float, float]:
        a = ((val0 - val2) * (y1 - y2) - (val1 - val2) * (y0 - y2)) / det
        b = ((x0 - x2) * (val1 - val2) - (x1 - x2) * (val0 - val2)) / det
        c = val2 - a * x2 - b * y2
        return a, b, c

    a, b, c = solve_for(u0, u1, u2)
    d, e, f = solve_for(v0, v1, v2)
    return (a, b, c, d, e, f)


def warp_triangle_to_canvas(
    canvas: Image.Image,
    src_img: Image.Image,
    src_tri: Tri,
    dst_tri: Tri,
    inset_px: float = 0.0,
) -> None:
    """Warp triangular patch `src_tri` from `src_img` onto `canvas` at `dst_tri`."""
    min_x = max(0, int(math.floor(min(p[0] for p in dst_tri))) - 2)
    min_y = max(0, int(math.floor(min(p[1] for p in dst_tri))) - 2)
    max_x = min(canvas.width, int(math.ceil(max(p[0] for p in dst_tri))) + 2)
    max_y = min(canvas.height, int(math.ceil(max(p[1] for p in dst_tri))) + 2)
    if max_x <= min_x or max_y <= min_y:
        return

    w = max_x - min_x
    h = max_y - min_y

    local_dst: Tri = (
        (dst_tri[0][0] - min_x, dst_tri[0][1] - min_y),
        (dst_tri[1][0] - min_x, dst_tri[1][1] - min_y),
        (dst_tri[2][0] - min_x, dst_tri[2][1] - min_y),
    )

    # Slight inset toward centroid if requested
    mask_tri = local_dst
    if inset_px > 0.0:
        cx = sum(p[0] for p in local_dst) / 3.0
        cy = sum(p[1] for p in local_dst) / 3.0
        pts = []
        for px, py in local_dst:
            dx, dy = px - cx, py - cy
            dist = math.hypot(dx, dy) or 1.0
            scale = max(0.0, (dist - inset_px) / dist)
            pts.append((cx + dx * scale, cy + dy * scale))
        mask_tri = (pts[0], pts[1], pts[2])

    coeffs = _solve_affine_inverse(src_tri, local_dst)
    src_rgba = src_img.convert("RGBA")
    warped = src_rgba.transform(
        (w, h),
        Image.Transform.AFFINE,
        coeffs,
        resample=Image.Resampling.BICUBIC,
        fillcolor=(255, 255, 255, 0),
    )

    # 2x supersampled anti-aliased triangle mask
    ss = 2
    mask = Image.new("L", (w * ss, h * ss), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.polygon([(p[0] * ss, p[1] * ss) for p in mask_tri], fill=255)
    mask = mask.resize((w, h), Image.Resampling.LANCZOS)

    # Combine with source alpha so white/transparent areas stay clean
    alpha = ImageChops.multiply(warped.getchannel("A"), mask)
    warped.putalpha(alpha)

    canvas.alpha_composite(warped, dest=(min_x, min_y))


def canonical_upright_triangle(width: float, height: float, margin: float = 0.0) -> Tri:
    """Equilateral upright triangle fitting inside (width, height)."""
    avail_w = width - 2 * margin
    avail_h = height - 2 * margin
    side = min(avail_w, avail_h / (SQRT3 / 2.0))
    tri_h = (SQRT3 / 2.0) * side
    cx = width / 2.0
    top_y = (height - tri_h) / 2.0
    bot_y = top_y + tri_h
    return (
        (cx, top_y),
        (cx - side / 2.0, bot_y),
        (cx + side / 2.0, bot_y),
    )


def detect_subject_bbox(img: Image.Image, white_threshold: int = 240) -> Tuple[int, int, int, int]:
    """Detect non-white / non-transparent bounding box of an animal illustration."""
    rgba = img.convert("RGBA")
    # Flatten transparency onto pure white for threshold check
    bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    bg.alpha_composite(rgba)
    rgb = bg.convert("RGB")
    gray = rgb.convert("L")
    # Binary mask: 255 where pixel is significantly darker than white
    mask = gray.point(lambda p: 255 if p < white_threshold else 0)
    bbox = mask.getbbox()
    if bbox is None:
        return (0, 0, img.width, img.height)
    # Also check saturation in case of very pale pastel colors
    hsv = rgb.convert("HSV")
    sat = hsv.getchannel("S").point(lambda s: 255 if s > 20 else 0)
    sbbox = sat.getbbox()
    if sbbox is not None:
        bbox = (
            min(bbox[0], sbbox[0]),
            min(bbox[1], sbbox[1]),
            max(bbox[2], sbbox[2]),
            max(bbox[3], sbbox[3]),
        )
    return bbox


def _trim_to_white_canvas(img: Image.Image, pad_ratio: float = 0.04) -> Image.Image:
    """Flatten image onto pure white and crop tightly to subject with gentle padding."""
    rgba = img.convert("RGBA")
    flat = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    flat.alpha_composite(rgba)
    bbox = detect_subject_bbox(flat)
    bw = bbox[2] - bbox[0]
    bh = bbox[3] - bbox[1]
    pad_x = int(bw * pad_ratio)
    pad_y = int(bh * pad_ratio)
    crop_box = (
        max(0, bbox[0] - pad_x),
        max(0, bbox[1] - pad_y),
        min(flat.width, bbox[2] + pad_x),
        min(flat.height, bbox[3] + pad_y),
    )
    return flat.crop(crop_box)


def extract_part_triangles(
    input_path: Path,
    mode: str,
    scale: float = 1.0,
    y_ratio: float = 0.45,
) -> Tuple[Dict[str, Tuple[Image.Image, Tri]], Image.Image]:
    """Return mapping {'t': (img, tri), 'b': (img, tri), 'h': (img, tri)} and preview image.

    Supported modes:
    - "parts": 3-panel horizontal image (3000x1000 or 3:1) OR directory with tail.png/body.png/head.png
    - "fan": continuous 3-triangle half-hexagon fan net (2400x1200 or 2:1)
    - "sideview": single horizontal side-view animal facing RIGHT on white background
    """
    if mode == "parts" and input_path.is_dir():
        parts = {}
        images = {}
        for role, fname in (("t", "tail.png"), ("b", "body.png"), ("h", "head.png")):
            p = input_path / fname
            if not p.exists():
                raise FileNotFoundError(f"Missing part image: {p}")
            im = Image.open(p).convert("RGBA")
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            bg.alpha_composite(im)
            tri = canonical_upright_triangle(bg.width, bg.height, margin=bg.width * 0.04)
            parts[role] = (bg, tri)
            images[role] = bg
        # Build side-by-side preview
        pw, ph = 400, 400
        preview = Image.new("RGBA", (pw * 3, ph), (255, 255, 255, 255))
        for i, role in enumerate(("t", "b", "h")):
            tile = ImageOps.contain(images[role], (pw - 20, ph - 20), Image.Resampling.LANCZOS)
            preview.alpha_composite(tile, (i * pw + (pw - tile.width) // 2, (ph - tile.height) // 2))
        return parts, preview

    raw = Image.open(input_path).convert("RGBA")
    flat = Image.new("RGBA", raw.size, (255, 255, 255, 255))
    flat.alpha_composite(raw)

    if mode == "parts":
        # 3 equal panels left-to-right: [Tail | Body | Head]
        pw = flat.width / 3.0
        ph = float(flat.height)
        parts = {}
        # Match guide_parts.png triangle geometry (margin = 5% of panel)
        for i, role in enumerate(("t", "b", "h")):
            x0 = int(round(i * pw))
            x1 = int(round((i + 1) * pw))
            panel = flat.crop((x0, 0, x1, flat.height))
            tri = canonical_upright_triangle(panel.width, panel.height, margin=min(panel.width, panel.height) * 0.06)
            parts[role] = (panel, tri)
        return parts, flat

    if mode == "fan":
        # Matches guide_fan.png (2400 x 1200):
        # Upper half of a regular hexagon centered at apex O = (w/2, h * 0.08)
        # Side length s = min(w / 2.2, h / 1.05)
        w, h = flat.size
        s = min(w / 2.2, h / 1.05)
        ox = w / 2.0
        oy = h * 0.08
        tri_h = (SQRT3 / 2.0) * s
        # 4 outer base vertices of upper half-hexagon pointing DOWN from O
        p0 = (ox - s, oy)                    # far left
        p1 = (ox - 0.5 * s, oy + tri_h)      # mid left
        p2 = (ox + 0.5 * s, oy + tri_h)      # mid right
        p3 = (ox + s, oy)                    # far right
        o = (ox, oy)
        # Canonical upright triangles: (Apex=O, BaseLeft, BaseRight)
        # Looking from outside with O up:
        parts = {
            "t": (flat, (o, p0, p1)),  # Tail (left)
            "b": (flat, (o, p1, p2)),  # Body (center)
            "h": (flat, (o, p2, p3)),  # Head (right)
        }
        return parts, flat

    if mode == "sideview":
        # Place the continuous right-facing animal directly across the unwrapped 3-triangle
        # tetrahedron fan (T | B | H) so that EVERY pixel crossing the fold seams O-p1 (Tail↔Body)
        # and O-p2 (Body↔Head) matches 100% pixel-for-pixel when folded into a 3D tetrahedron!
        cropped = _trim_to_white_canvas(flat, pad_ratio=0.02)
        cw, ch = cropped.size

        fw, fh = 2400, 1200
        fan_canvas = Image.new("RGBA", (fw, fh), (255, 255, 255, 255))
        s = min(fw / 2.2, fh / 1.05)  # ~1090.9
        ox = fw / 2.0
        oy = fh * 0.08
        tri_h = (SQRT3 / 2.0) * s
        o = (ox, oy)
        p0 = (ox - s, oy)
        p1 = (ox - 0.5 * s, oy + tri_h)
        p2 = (ox + 0.5 * s, oy + tri_h)
        p3 = (ox + s, oy)

        # At vertical band y ∈ [0.36*tri_h, 0.96*tri_h] below O, the fan spans roughly:
        #   - Top edge width ≈ 0.72 * s (at y=0.36*tri_h)
        #   - Bottom edge width ≈ 1.00 * s (at y=tri_h) for B, plus angled wings of T and H
        # Placing the animal so its full width ≈ 1.48 * s and its bottom/feet sit near y = oy + 0.96*tri_h
        # ensures the Tail clearly crosses O-p1 into T, the Body fills B, and the Head clearly crosses
        # O-p2 into H with generous continuous fur/neck/rump overlap right across both fold seams!
        # At y = oy + 0.56 * tri_h, center triangle B is ~0.56 * s wide.
        # Placing the full animal at target_w ≈ 1.12 * s, target_h ≈ 0.64 * tri_h
        # centered near (ox, oy + 0.54 * tri_h) ensures:
        #   - Tail & rump extend clearly into left triangle T (crossed cleanly by O-p1)
        #   - Torso fills center triangle B from edge to edge
        #   - Head & face extend clearly into right triangle H (crossed cleanly by O-p2)
        # At y = oy + 0.45 * tri_h, center triangle B is only ~0.45 * s wide.
        # Using a larger animal box (1.54 * s wide, 0.92 * tri_h tall) centered around
        # y_ratio=0.45 ensures even taller/compact animals (rooster, shiba, goat, cat, dog)
        # project bold, unmistakable Tail (T) and Head (H) segments across both fold seams!
        target_w = int(s * 1.54 * scale)
        target_h = int(tri_h * 0.92 * scale)
        fitted = ImageOps.contain(cropped, (target_w, target_h), Image.Resampling.LANCZOS)

        paste_x = int(ox - fitted.width / 2.0)
        desired_cy = oy + tri_h * y_ratio
        paste_y = int(desired_cy - fitted.height / 2.0)
        max_y = int(oy + tri_h * 0.97 - fitted.height)
        min_y = int(oy + tri_h * 0.03)
        paste_y = max(min_y, min(max_y, paste_y))
        fan_canvas.alpha_composite(fitted, (paste_x, paste_y))

        parts = {
            "t": (fan_canvas, (o, p0, p1)),
            "b": (fan_canvas, (o, p1, p2)),
            "h": (fan_canvas, (o, p2, p3)),
        }
        return parts, cropped

    raise ValueError(f"Unsupported mode: {mode!r}. Use 'sideview', 'parts', or 'fan'.")


def draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    p0: Point,
    p1: Point,
    color: Tuple[int, int, int, int],
    width: int = 3,
    dash: float = 14.0,
    gap: float = 9.0,
) -> None:
    """Draw a crisp dashed line segment on a PIL ImageDraw."""
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return
    ux, uy = dx / length, dy / length
    dist = 0.0
    while dist < length:
        end = min(length, dist + dash)
        draw.line(
            [
                (p0[0] + ux * dist, p0[1] + uy * dist),
                (p0[0] + ux * end, p0[1] + uy * end),
            ],
            fill=color,
            width=width,
        )
        dist += dash + gap


def render_hexagram_star(
    parts: Dict[str, Tuple[Image.Image, Tri]],
    size: Tuple[int, int] = (1600, 1450),
    side: float = 410.0,
    center: Optional[Point] = None,
    transparent_bg: bool = False,
    show_answer_key: bool = False,
    font_bold_path: Optional[str] = None,
) -> Image.Image:
    """Render the complete 12-triangle C1(1) hexagram puzzle star."""
    from PIL import ImageFont

    if center is None:
        center = (size[0] / 2.0, size[1] / 2.0)

    bg_color = (255, 255, 255, 0) if transparent_bg else (255, 255, 255, 255)
    canvas = Image.new("RGBA", size, bg_color)
    verts = hexagram_vertices(side, center)

    # First fill the entire hexagram interior pure white (so blank cell & gaps are crisp white)
    white_layer = Image.new("RGBA", size, (0, 0, 0, 0))
    wdraw = ImageDraw.Draw(white_layer)
    outer_poly = [verts[k] for k in OUTER_BOUNDARY_KEYS]
    wdraw.polygon(outer_poly, fill=(255, 255, 255, 255))
    canvas.alpha_composite(white_layer)

    # Warp each textured triangle
    for cell in C1_1_CELLS:
        if cell.role == "blank":
            continue
        src_img, src_tri = parts[cell.role]
        dst_tri: Tri = (verts[cell.verts[0]], verts[cell.verts[1]], verts[cell.verts[2]])
        warp_triangle_to_canvas(canvas, src_img, src_tri, dst_tri, inset_px=0.5)

    overlay = Image.new("RGBA", size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    # Draw subtle internal fold lines
    for a, b in INNER_FOLD_SEGMENTS:
        draw_dashed_line(odraw, verts[a], verts[b], (110, 110, 118, 220), width=max(2, int(side * 0.0055)), dash=11, gap=8)

    # Draw crisp solid outer cut boundary
    cut_w = max(3, int(side * 0.009))
    odraw.polygon(outer_poly, outline=(36, 36, 40, 255), width=cut_w)
    # Re-stroke with closed line for sharp corners
    for i in range(len(OUTER_BOUNDARY_KEYS)):
        p0 = verts[OUTER_BOUNDARY_KEYS[i]]
        p1 = verts[OUTER_BOUNDARY_KEYS[(i + 1) % len(OUTER_BOUNDARY_KEYS)]]
        odraw.line([p0, p1], fill=(36, 36, 40, 255), width=cut_w, joint="curve")

    # Draw solution highlight overlay for Teacher Answer Key
    if show_answer_key:
        sol_colors = {
            "b": (234, 88, 12, 85),   # warm terracotta orange
            "h": (22, 163, 74, 85),   # forest green
            "t": (37, 99, 235, 85),   # clear cobalt blue
        }
        sol_borders = {
            "b": (194, 65, 12, 240),
            "h": (21, 128, 61, 240),
            "t": (29, 78, 216, 240),
        }
        try:
            badge_font = ImageFont.truetype(font_bold_path, int(side * 0.095)) if font_bold_path else ImageFont.load_default()
        except OSError:
            badge_font = ImageFont.load_default()
        small_font = ImageFont.truetype(font_bold_path, int(side * 0.068)) if font_bold_path else badge_font

        for cell in C1_1_CELLS:
            if not cell.is_solution:
                continue
            pts = [verts[k] for k in cell.verts]
            odraw.polygon(pts, fill=sol_colors[cell.role])
            for i in range(3):
                odraw.line([pts[i], pts[(i + 1) % 3]], fill=sol_borders[cell.role], width=max(5, int(side * 0.014)))

            # Centered pill badge with cell ID + role
            cx = sum(p[0] for p in pts) / 3.0
            cy = sum(p[1] for p in pts) / 3.0
            text = f"{cell.label}\n{ROLE_NAMES_ZH[cell.role]}"
            bbox = odraw.multiline_textbbox((0, 0), text, font=small_font, align="center", spacing=4)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            pad_x, pad_y = 14, 8
            odraw.rounded_rectangle(
                [cx - tw / 2 - pad_x, cy - th / 2 - pad_y, cx + tw / 2 + pad_x, cy + th / 2 + pad_y],
                radius=12,
                fill=(255, 255, 255, 235),
                outline=sol_borders[cell.role],
                width=3,
            )
            odraw.multiline_text(
                (cx, cy),
                text,
                fill=sol_borders[cell.role],
                font=small_font,
                anchor="mm",
                align="center",
                spacing=4,
            )

    # Draw prominent RED DASHED SLIT (缺口) from V0 to O
    slit_p0, slit_p1 = verts[SLIT_SEGMENT[0]], verts[SLIT_SEGMENT[1]]
    slit_w = max(5, int(side * 0.013))
    # White halo behind slit so it reads clearly on top of any fur/color
    odraw.line([slit_p0, slit_p1], fill=(255, 255, 255, 220), width=slit_w + 4)
    draw_dashed_line(odraw, slit_p0, slit_p1, (220, 38, 38, 255), width=slit_w, dash=14, gap=8)

    # Small scissor indicator badge centered neatly in the top V-notch above V0
    try:
        slit_font = ImageFont.truetype(font_bold_path, max(18, int(side * 0.064))) if font_bold_path else ImageFont.load_default()
    except OSError:
        slit_font = ImageFont.load_default()
    label = "剪開缺口 ▼"
    lx, ly = slit_p0[0], slit_p0[1] - side * 0.165
    lb = odraw.textbbox((lx, ly), label, font=slit_font, anchor="mm")
    odraw.rounded_rectangle(
        [lb[0] - 12, lb[1] - 6, lb[2] + 12, lb[3] + 6],
        radius=12,
        fill=(255, 255, 255, 240),
        outline=(220, 38, 38, 220),
        width=2,
    )
    odraw.text((lx, ly), label, fill=(220, 38, 38, 255), font=slit_font, anchor="mm")

    canvas.alpha_composite(overlay)
    return canvas


def render_folded_fan_preview(
    parts: Dict[str, Tuple[Image.Image, Tri]],
    size: Tuple[int, int] = (1200, 720),
) -> Image.Image:
    """Render the 3 solution triangles glued together as the folded tetrahedron fan
    so users can visually verify that Tail↔Body and Body↔Head seams connect seamlessly!
    """
    canvas = Image.new("RGBA", size, (255, 255, 255, 255))
    s = min(size[0] / 2.25, size[1] / 1.08)
    ox, oy = size[0] / 2.0, size[1] * 0.08
    tri_h = (SQRT3 / 2.0) * s
    o = (ox, oy)
    p0 = (ox - s, oy)
    p1 = (ox - 0.5 * s, oy + tri_h)
    p2 = (ox + 0.5 * s, oy + tri_h)
    p3 = (ox + s, oy)

    fan_tris = [
        ("t", (o, p0, p1)),
        ("b", (o, p1, p2)),
        ("h", (o, p2, p3)),
    ]
    for role, dst in fan_tris:
        src_img, src_tri = parts[role]
        warp_triangle_to_canvas(canvas, src_img, src_tri, dst, inset_px=0.0)

    draw = ImageDraw.Draw(canvas)
    for _, dst in fan_tris:
        draw.polygon(dst, outline=(70, 70, 80, 220), width=3)
    draw_dashed_line(draw, o, p1, (22, 163, 74, 230), width=4, dash=10, gap=7)
    draw_dashed_line(draw, o, p2, (22, 163, 74, 230), width=4, dash=10, gap=7)
    return canvas


def find_cjk_fonts() -> Tuple[Optional[str], Optional[str]]:
    """Return (regular_font_path, bold_font_path) available on Windows/Linux/macOS."""
    regular_candidates = [
        r"C:\Windows\Fonts\msjh.ttc",
        r"C:\Windows\Fonts\kaiu.ttf",
        r"C:\Windows\Fonts\mingliu.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansTC-Regular.ttf",
    ]
    bold_candidates = [
        r"C:\Windows\Fonts\msjhbd.ttc",
        r"C:\Windows\Fonts\msjh.ttc",
        r"C:\Windows\Fonts\kaiu.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansTC-Bold.ttf",
    ]
    reg = next((p for p in regular_candidates if Path(p).exists()), None)
    bold = next((p for p in bold_candidates if Path(p).exists()), reg)
    return reg, bold
