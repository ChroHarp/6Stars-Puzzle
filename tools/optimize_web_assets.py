"""Optimize generated puzzle PNGs in web/assets/puzzles/ using 256-color palette
quantization (no dithering) so edges and pure white backgrounds stay razor-sharp
while reducing total static site size dramatically for fast loading and deploys.
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PUZZLES_DIR = ROOT / "web" / "assets" / "puzzles"


def main() -> None:
    before = 0
    after = 0
    count = 0
    for png in sorted(PUZZLES_DIR.rglob("*.png")):
        orig_size = png.stat().st_size
        before += orig_size
        with Image.open(png) as im:
            if im.mode != "RGB":
                rgba = im.convert("RGBA")
                bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                bg.alpha_composite(rgba)
                rgb = bg.convert("RGB")
            else:
                rgb = im.copy()
            pal = rgb.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
            pal.save(png, "PNG", optimize=True)
        new_size = png.stat().st_size
        after += new_size
        count += 1

    print(f"Optimized {count} PNGs: {before/1024/1024:.2f} MB -> {after/1024/1024:.2f} MB ({after/max(1,before)*100:.1f}%)")
    total_web = sum(f.stat().st_size for f in (ROOT / "web").rglob("*") if f.is_file())
    print(f"Total web/ size now: {total_web/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
