"""Draft helper for SE-3: tile the top-right corner of every PDF page into labelled
contact sheets so each printed page number can be read by eye.

Usage: python tools/montage_pagenums.py OUT_DIR [PDF]
"""
import sys
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
COLS, ROWS = 3, 8
DPI = 110


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    pdf = sys.argv[2] if len(sys.argv) > 2 else str(ROOT / "source" / "Peter-Thesis.pdf")
    doc = pymupdf.open(pdf)
    per = COLS * ROWS
    for start in range(0, len(doc), per):
        tiles = []
        for i in range(start, min(start + per, len(doc))):
            page = doc[i]
            r = page.rect
            clip = pymupdf.Rect(r.width * 0.5, 0, r.width, r.height * 0.14)
            pix = page.get_pixmap(dpi=DPI, clip=clip)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            ImageDraw.Draw(img).text((4, 4), f"idx {i}", fill=(255, 0, 0))
            tiles.append(img)
        w, h = tiles[0].size
        sheet = Image.new("RGB", (w * COLS, h * ROWS), "white")
        for n, t in enumerate(tiles):
            sheet.paste(t, ((n % COLS) * w, (n // COLS) * h))
        sheet.save(out / f"sheet-{start:03d}.png")


if __name__ == "__main__":
    main()
