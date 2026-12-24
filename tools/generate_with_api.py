"""Generate a spec-compliant animal illustration via Gemini API, validate it,
and build the printable Six-Star Animal Origami Puzzle template automatically.

Prerequisites:
    pip install google-genai Pillow
    set GEMINI_API_KEY=your_api_key_here

Usage:
    python tools/generate_with_api.py --id penguin --name "企鵝" --en-name "Penguin" \
        --animal-desc "cute fluffy emperor penguin" --category "野生動物" --register
"""

from __future__ import annotations

import argparse
import os
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image

from generate_template import generate_puzzle_package
from validate_input import validate_image

ROOT = Path(__file__).resolve().parent.parent


def build_sideview_prompt(animal_desc: str, style: str = "") -> str:
    style_clause = f"rendered in {style.strip()}" if style.strip() else "in any clean print-friendly visual style"
    return (
        f"A single {animal_desc} {style_clause}, "
        "strict full-body side profile facing RIGHT, standing horizontally with an elongated stance "
        "(subject width clearly greater than height, roughly 1.5:1 to 2:1 aspect ratio). "
        "Distinct tail extending clearly into the LEFT third, torso in the CENTER third, "
        "head extending clearly into the RIGHT third. Avoid compact sitting or curled-up poses. "
        "Entire subject fully inside the frame with generous blank margin on all sides. "
        "Isolated on a completely pure solid white background (#FFFFFF). "
        "No ground, no floor, no cast shadows, no props, no text, no watermark, no frame, no borders. "
        "Landscape 16:9 canvas."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="使用 Gemini API 生成符合規範的動物圖並自動套版")
    parser.add_argument("--id", required=True, help="英文 ID，例如 penguin")
    parser.add_argument("--name", required=True, help="中文名稱，例如 企鵝")
    parser.add_argument("--en-name", default="", help="英文名稱")
    parser.add_argument("--animal-desc", required=True, help="動物英文外觀描述")
    parser.add_argument("--style", default="", help="選填：自訂畫風（如 watercolor, pixel art, 3D clay, ink line art）")
    parser.add_argument("--category", default="萌寵", help="分類標籤")
    parser.add_argument("--model", default="gemini-2.5-flash-image", help="Gemini 影像生成模型名稱")
    parser.add_argument("--register", action="store_true", help="生成後自動註冊至網頁清單")
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("[ERROR] 找不到環境變數 GEMINI_API_KEY。")
        print("請先設定：")
        print("  PowerShell: $env:GEMINI_API_KEY=\"你的金鑰\"")
        print("  CMD:        set GEMINI_API_KEY=你的金鑰")
        print("  macOS/Linux: export GEMINI_API_KEY=\"你的金鑰\"")
        return 1

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        print("[ERROR] 尚未安裝 google-genai 套件，請先執行：pip install google-genai")
        return 1

    prompt = build_sideview_prompt(args.animal_desc, args.style)
    print(f"正在呼叫 Gemini API ({args.model}) 生成「{args.name}」...")

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=args.model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
        ),
    )

    image_bytes = None
    for part in response.candidates[0].content.parts:
        if getattr(part, "inline_data", None) and part.inline_data.data:
            image_bytes = part.inline_data.data
            break

    if not image_bytes:
        print("[ERROR] API 未回傳圖片內容，請檢查模型名稱或金鑰權限。")
        return 1

    out_dir = ROOT / "inputs" / "animals"
    out_dir.mkdir(parents=True, exist_ok=True)
    img_path = out_dir / f"{args.id}.png"
    img = Image.open(BytesIO(image_bytes)).convert("RGBA")
    img.save(img_path, "PNG")
    print(f"[OK] 已儲存原圖：{img_path}")

    ok, errors, warnings = validate_image(img_path, "sideview")
    for e in errors:
        print(f"  [ERROR] {e}")
    for w in warnings:
        print(f"  [WARN]  {w}")
    if not ok:
        print("[STOP] 圖片未通過規範檢查，請調整提示詞後重新生成。")
        return 1

    generate_puzzle_package(
        input_path=img_path,
        mode="sideview",
        puzzle_id=args.id,
        name_zh=args.name,
        name_en=args.en_name or args.id.replace("-", " ").title(),
        category=args.category,
        register=args.register,
    )
    print(f"[DONE] 完成！請重新整理網頁或查看 web/assets/puzzles/{args.id}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
