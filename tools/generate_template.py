"""Generate print-ready A4 PDF/PNG worksheets, star previews, and teacher answer keys
from spec-compliant animal images.

Usage:
    python tools/generate_template.py --input inputs/animals/shiba.png --mode sideview \
        --id shiba-inu --name "柴犬" --en-name "Shiba Inu" --category "萌寵" --register
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont, ImageOps

from geometry import (
    draw_dashed_line,
    extract_part_triangles,
    find_cjk_fonts,
    render_hexagram_star,
)

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
PUZZLES_DIR = WEB_DIR / "assets" / "puzzles"
REGISTRY_PATH = WEB_DIR / "data" / "puzzles.json"

# A4 at 300 DPI
A4_W, A4_H = 2480, 3508


def build_a4_worksheet(
    star_img: Image.Image,
    name_zh: str,
    name_en: str,
    credit: str,
    badge_text: str = "C1(1) 唯一解經典版",
    subtitle_note: str = "挑戰：剪下外框與紅色缺口，將六角星摺成正四面體，拼出一隻完整的立體動物！",
) -> Image.Image:
    """Compose a clean, classroom-ready A4 (300 DPI) printable worksheet."""
    reg_path, bold_path = find_cjk_fonts()

    def font(path: Optional[str], size: int):
        try:
            return ImageFont.truetype(path, size) if path else ImageFont.load_default()
        except OSError:
            return ImageFont.load_default()

    f_badge = font(bold_path, 34)
    f_title = font(bold_path, 92)
    f_en = font(reg_path, 42)
    f_sub = font(reg_path, 38)
    f_step_h = font(bold_path, 38)
    f_body = font(reg_path, 33)
    f_foot = font(reg_path, 28)

    page = Image.new("RGBA", (A4_W, A4_H), (255, 255, 255, 255))
    draw = ImageDraw.Draw(page)

    # Outer gentle decorative border
    margin = 90
    draw.rounded_rectangle(
        [margin, margin, A4_W - margin, A4_H - margin],
        radius=36,
        outline=(214, 206, 194, 255),
        width=5,
    )

    # Top accent bar
    draw.rounded_rectangle(
        [margin + 36, margin + 36, A4_W - margin - 36, margin + 52],
        radius=8,
        fill=(194, 92, 54, 255),
    )

    # Header badge
    badge_bbox = draw.textbbox((0, 0), badge_text, font=f_badge)
    bw = badge_bbox[2] - badge_bbox[0] + 56
    bx = (A4_W - bw) / 2
    by = 195
    draw.rounded_rectangle([bx, by, bx + bw, by + 62], radius=31, fill=(247, 237, 226, 255), outline=(194, 92, 54, 255), width=3)
    draw.text((A4_W / 2, by + 31), badge_text, fill=(160, 68, 35, 255), font=f_badge, anchor="mm")

    # Main Title
    draw.text((A4_W / 2, 340), f"六角星立體動物拼圖 — {name_zh}", fill=(42, 38, 34, 255), font=f_title, anchor="mm")
    if name_en:
        draw.text((A4_W / 2, 422), name_en, fill=(120, 110, 98, 255), font=f_en, anchor="mm")

    # Brief instructions
    draw.text((A4_W / 2, 495), subtitle_note, fill=(72, 66, 60, 255), font=f_sub, anchor="mm")

    # Centered Star (fit nicely at ~2150px wide so folded tetrahedron is ~5.2 cm — ideal for elementary hands)
    star_fit = ImageOps.contain(star_img, (2180, 1980), Image.Resampling.LANCZOS)
    sx = (A4_W - star_fit.width) // 2
    sy = 570 + (2000 - star_fit.height) // 2
    page.alpha_composite(star_fit, (sx, sy))

    # Bottom Legend & Folding Steps Box
    box_top = 2630
    box_bot = 3190
    draw.rounded_rectangle(
        [170, box_top, A4_W - 170, box_bot],
        radius=28,
        fill=(250, 247, 242, 255),
        outline=(214, 206, 194, 255),
        width=3,
    )

    # Legend row
    ly = box_top + 78
    draw.text((235, ly), "圖例說明：", fill=(42, 38, 34, 255), font=f_step_h, anchor="lm")

    # Solid cut line sample
    draw.line([(470, ly), (590, ly)], fill=(36, 36, 40, 255), width=7)
    draw.text((612, ly), "實線：沿外框剪下", fill=(60, 56, 52, 255), font=f_body, anchor="lm")

    # Dashed fold line sample
    draw_dashed_line(draw, (995, ly), (1115, ly), (110, 110, 118, 255), width=5, dash=14, gap=10)
    draw.text((1137, ly), "灰虛線：內摺／外摺線", fill=(60, 56, 52, 255), font=f_body, anchor="lm")

    # Red slit sample
    draw_dashed_line(draw, (1580, ly), (1700, ly), (220, 38, 38, 255), width=8, dash=14, gap=8)
    draw.text((1722, ly), "紅虛線：剪開一道缺口", fill=(185, 28, 28, 255), font=f_body, anchor="lm")

    # Divider
    draw.line([(230, box_top + 140), (A4_W - 230, box_top + 140)], fill=(224, 216, 204, 255), width=3)

    # Mini 4-step instructions
    steps = [
        ("① 剪下", "沿黑色實線剪下六角星，\n並剪開上方紅色缺口。"),
        ("② 壓摺痕", "沿內部灰色虛線來回\n正反壓出清楚摺痕。"),
        ("③ 找部位", "避開重複的干擾圖，\n找出正確頭、身、尾。"),
        ("④ 摺立體", "先摺成平行四邊形展開圖，\n再合攏成正四面體！"),
    ]
    col_w = (A4_W - 440) / 4
    for i, (st_title, st_desc) in enumerate(steps):
        cx = 220 + col_w * i + col_w / 2
        draw.text((cx, box_top + 225), st_title, fill=(194, 92, 54, 255), font=f_step_h, anchor="mm")
        draw.multiline_text((cx, box_top + 335), st_desc, fill=(72, 66, 60, 255), font=f_body, anchor="mm", align="center", spacing=14)

    # Name / Class fill-in line + Credit footer
    draw.text((220, 3260), "班級：__________     座號：______     姓名：______________     完成日期：____ / ____", fill=(90, 84, 78, 255), font=f_body, anchor="lm")
    draw.text((A4_W / 2, 3348), credit, fill=(130, 122, 112, 255), font=f_foot, anchor="mm")

    return page


def upsert_registry(entry: dict) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    if REGISTRY_PATH.exists():
        data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    else:
        data = {"puzzles": []}

    puzzles = data.get("puzzles", [])
    idx = next((i for i, p in enumerate(puzzles) if p.get("id") == entry["id"]), None)
    if idx is not None:
        puzzles[idx] = entry
    else:
        puzzles.append(entry)

    data["updatedAt"] = datetime.now().strftime("%Y-%m-%d")
    data["puzzles"] = puzzles
    REGISTRY_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def generate_puzzle_package(
    input_path: Path,
    mode: str,
    puzzle_id: str,
    name_zh: str,
    name_en: str,
    category: str,
    description: str = "",
    author: str = "六角星動物拼圖產生器",
    credit: str = "理論改編自中華民國第 65 屆全國科展國小數學組第一名《尋找迷失的立體羊》",
    register: bool = False,
    scale: float = 1.0,
    y_ratio: float = 0.45,
) -> Path:
    _, bold_path = find_cjk_fonts()
    out_dir = PUZZLES_DIR / puzzle_id
    out_dir.mkdir(parents=True, exist_ok=True)

    parts, preview_src = extract_part_triangles(input_path, mode, scale=scale, y_ratio=y_ratio)

    # Save clean source preview
    preview_resized = ImageOps.contain(preview_src, (1200, 900), Image.Resampling.LANCZOS)
    preview_bg = Image.new("RGBA", preview_resized.size, (255, 255, 255, 255))
    preview_bg.alpha_composite(preview_resized)
    preview_bg.convert("RGB").save(out_dir / "preview_source.png", "PNG")

    # Star preview (student)
    star_img = render_hexagram_star(
        parts,
        size=(1600, 1450),
        side=410.0,
        center=(800.0, 745.0),
        transparent_bg=False,
        show_answer_key=False,
        font_bold_path=bold_path,
    )
    star_img.save(out_dir / "puzzle_star.png", "PNG")

    # Teacher Answer Key
    ans_img = render_hexagram_star(
        parts,
        size=(1600, 1450),
        side=410.0,
        center=(800.0, 745.0),
        transparent_bg=False,
        show_answer_key=True,
        font_bold_path=bold_path,
    )
    ans_img.save(out_dir / "answer_key.png", "PNG")

    # High-res star specifically for 300 DPI A4 worksheet
    star_hires = render_hexagram_star(
        parts,
        size=(2200, 2000),
        side=565.0,
        center=(1100.0, 1020.0),
        transparent_bg=True,
        show_answer_key=False,
        font_bold_path=bold_path,
    )
    a4_img = build_a4_worksheet(
        star_img=star_hires,
        name_zh=name_zh,
        name_en=name_en,
        credit=credit,
    )
    a4_img.convert("RGB").save(out_dir / "puzzle_a4.png", "PNG")
    a4_img.convert("RGB").save(out_dir / "puzzle_a4.pdf", "PDF", resolution=300.0)

    if register:
        entry = {
            "id": puzzle_id,
            "name": name_zh,
            "enName": name_en,
            "category": category,
            "mode": mode,
            "module": "C1(1)",
            "dif": 1.5,
            "difficultyLabel": "經典入門",
            "description": description or f"套用經典 C1(1) 唯一解結構的{name_zh}六角星拼圖，包含 3 頭、5 身體、3 尾巴與 1 空白格。",
            "author": author,
            "credit": credit,
            "isOriginal": False,
            "assets": {
                "star": f"assets/puzzles/{puzzle_id}/puzzle_star.png",
                "a4Png": f"assets/puzzles/{puzzle_id}/puzzle_a4.png",
                "a4Pdf": f"assets/puzzles/{puzzle_id}/puzzle_a4.pdf",
                "answerKey": f"assets/puzzles/{puzzle_id}/answer_key.png",
                "source": f"assets/puzzles/{puzzle_id}/preview_source.png",
            },
        }
        upsert_registry(entry)

    print(f"[OK] Generated puzzle package: {out_dir}")
    return out_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="將動物圖片轉為六角星立體拼圖 A4 學習單模板")
    parser.add_argument("--input", required=True, type=Path, help="動物圖片路徑或 parts 資料夾")
    parser.add_argument("--mode", choices=["sideview", "parts", "fan"], default="sideview")
    parser.add_argument("--id", required=True, help="英文 slug ID，例如 shiba-inu")
    parser.add_argument("--name", required=True, help="中文名稱，例如 柴犬")
    parser.add_argument("--en-name", default="", help="英文名稱，例如 Shiba Inu")
    parser.add_argument("--category", default="萌寵", help="分類標籤")
    parser.add_argument("--description", default="", help="卡片簡介")
    parser.add_argument("--author", default="六角星動物拼圖產生器", help="作者名稱")
    parser.add_argument(
        "--credit",
        default="理論改編自中華民國第 65 屆全國科展國小數學組第一名《尋找迷失的立體羊》",
        help="頁尾來源說明",
    )
    parser.add_argument("--scale", type=float, default=1.0, help="sideview 模式動物縮放倍率（預設 1.0）")
    parser.add_argument("--y-ratio", type=float, default=0.45, help="sideview 模式動物垂直中心比例（預設 0.45，越小頭尾越多）")
    parser.add_argument("--register", action="store_true", help="自動登記至 web/data/puzzles.json")
    args = parser.parse_args()

    generate_puzzle_package(
        input_path=args.input,
        mode=args.mode,
        puzzle_id=args.id,
        name_zh=args.name,
        name_en=args.en_name,
        category=args.category,
        description=args.description,
        author=args.author,
        credit=args.credit,
        register=args.register,
        scale=args.scale,
        y_ratio=args.y_ratio,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
