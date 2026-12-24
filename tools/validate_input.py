"""Validate input animal images against SPEC.md rules before template generation.

Usage:
    python tools/validate_input.py <image_path> --mode <sideview|parts|fan>
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageStat

from geometry import detect_subject_bbox


def check_corner_brightness(rgb: Image.Image) -> Tuple[float, float]:
    """Return (mean_brightness, max_stddev) across four small corner patches."""
    w, h = rgb.size
    pw = max(10, min(40, w // 20))
    ph = max(10, min(40, h // 20))
    corners = [
        (0, 0, pw, ph),
        (w - pw, 0, w, ph),
        (0, h - ph, pw, h),
        (w - pw, h - ph, w, h),
    ]
    means = []
    stds = []
    for box in corners:
        stat = ImageStat.Stat(rgb.crop(box).convert("L"))
        means.append(stat.mean[0])
        stds.append(stat.stddev[0])
    return sum(means) / 4.0, max(stds)


def region_content_ratio(rgb: Image.Image, box: Tuple[int, int, int, int]) -> float:
    """Fraction of pixels in `box` that are non-white (subject ink/color)."""
    crop = rgb.crop(box)
    gray = crop.convert("L")
    hist = gray.histogram()
    total = sum(hist) or 1
    non_white = sum(hist[:240])
    return non_white / total


def validate_image(path: Path, mode: str) -> Tuple[bool, List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []

    if not path.exists():
        return False, [f"找不到檔案：{path}"], []

    if mode == "parts" and path.is_dir():
        for fname in ("tail.png", "body.png", "head.png"):
            p = path / fname
            if not p.exists():
                errors.append(f"缺少部位圖檔：{p}")
            else:
                try:
                    im = Image.open(p)
                    if im.width < 300 or im.height < 300:
                        warnings.append(f"{fname} 解析度偏低 ({im.width}x{im.height})，建議 ≥ 600x600。")
                except Exception as exc:
                    errors.append(f"無法讀取 {fname}：{exc}")
        return len(errors) == 0, errors, warnings

    try:
        raw = Image.open(path).convert("RGBA")
    except Exception as exc:
        return False, [f"無法開啟圖片：{exc}"], []

    w, h = raw.size
    ratio = w / h if h else 0.0

    # Resolution checks
    if w < 900:
        errors.append(f"寬度過低 ({w}px)，最低需 900px 以上以確保 A4 印刷清晰。")
    elif w < 1200:
        warnings.append(f"寬度 {w}px 可用，建議 1500px 以上印刷品質最佳。")

    # Aspect ratio checks
    if mode == "parts":
        if not (2.4 <= ratio <= 3.6):
            warnings.append(f"parts 模式建議長寬比為 3:1（如 3000×1000），目前為 {ratio:.2f}:1 ({w}×{h})。")
    elif mode == "fan":
        if not (1.6 <= ratio <= 2.4):
            warnings.append(f"fan 模式建議長寬比為 2:1（如 2400×1200），目前為 {ratio:.2f}:1 ({w}×{h})。")
    elif mode == "sideview":
        if not (1.1 <= ratio <= 2.4):
            warnings.append(f"sideview 模式建議橫向圖（約 16:9 或 4:3），目前為 {ratio:.2f}:1 ({w}×{h})。")

    # Background cleanliness check
    bg = Image.new("RGBA", raw.size, (255, 255, 255, 255))
    bg.alpha_composite(raw)
    rgb = bg.convert("RGB")
    mean_bg, max_std = check_corner_brightness(rgb)
    if mean_bg < 215:
        errors.append(f"角落背景過暗（平均亮度 {mean_bg:.1f}/255），請使用純白 #FFFFFF 背景或透明背景。")
    elif mean_bg < 238:
        warnings.append(f"角落背景非純白（平均亮度 {mean_bg:.1f}/255），套版時邊緣可能出現微淡底色。")
    if max_std > 22:
        warnings.append(f"角落背景有雜訊或物件（標準差 {max_std:.1f}），請保持背景乾淨無邊框。")

    # Three-region content check
    labels = ["左側（尾巴）", "中間（身體）", "右側（頭部）"]
    for i, label in enumerate(labels):
        x0 = int(w * i / 3)
        x1 = int(w * (i + 1) / 3)
        frac = region_content_ratio(rgb, (x0, 0, x1, h))
        if frac < 0.015:
            warnings.append(f"{label}區域內容偏少（僅 {frac*100:.1f}% 非白像素），請確認動物構圖居中且完整。")
        elif frac > 0.92:
            warnings.append(f"{label}區域非白像素高達 {frac*100:.1f}%，可能存在背景填色。")

    # Subject bounding-box aspect ratio check for sideview mode
    if mode == "sideview":
        bbox = detect_subject_bbox(bg)
        bw = max(1, bbox[2] - bbox[0])
        bh = max(1, bbox[3] - bbox[1])
        aspect = bw / bh
        print(f"  [INFO]  主體外框：{bw}×{bh} px（寬高比 {aspect:.2f}:1；建議 1.40–2.20:1）")
        if aspect < 1.25:
            warnings.append(
                f"主體寬高比偏方／偏高（{aspect:.2f}:1 < 1.25），套版時頭（外5）與尾（外4）可能偏小。"
                "建議改用橫向舒展姿勢，或在 generate_template.py 加上 --scale 1.08 --y-ratio 0.42 微調。"
            )
        elif aspect > 3.8:
            warnings.append(
                f"主體寬高比極細長（{aspect:.2f}:1 > 3.8），套版後上下比例可能偏細，建議檢視預覽圖。"
            )

    return len(errors) == 0, errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="檢查動物圖片是否符合六角星拼圖生圖規範")
    parser.add_argument("input", type=Path, help="圖片路徑（或 parts 模式的資料夾路徑）")
    parser.add_argument("--mode", choices=["sideview", "parts", "fan"], default="sideview")
    args = parser.parse_args()

    ok, errors, warnings = validate_image(args.input, args.mode)
    print(f"檢查檔案：{args.input} (mode={args.mode})")
    for e in errors:
        print(f"  [ERROR] {e}")
    for w in warnings:
        print(f"  [WARN]  {w}")
    if ok and not warnings:
        print("  [PASS]  完全符合規範，可直接執行 generate_template.py！")
        return 0
    if ok:
        print("  [PASS*] 基本符合規範（有提醒事項），建議確認後套版。")
        return 0
    print("  [FAIL]  未通過檢查，請修正錯誤後再試。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
