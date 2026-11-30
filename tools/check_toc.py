"""SE-12 helper: look up each section-level table-of-contents entry in the page map and
render its page, so the heading can be confirmed by eye.

Usage: python tools/check_toc.py OUT_DIR

Prints one line per entry (number, title, TOC page, PDF index) and writes sheets of two
labelled pages side by side into OUT_DIR. The verdicts are made by reading the sheets; they
are recorded in docs/page-map.md.
"""
import json
import sys
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
DPI = 100

# Transcribed by eye from printed pages iv to vii (PDF indices 6 to 9): (number, title, page).
TOC = [
    ("1.1", "General", 1), ("1.2", "Review of Previous Work", 3),
    ("1.2.1", "Static substructuring", 3), ("1.2.2", "Dynamic substructuring", 5),
    ("1.3", "Present Study", 8),
    ("2.1", "Introduction", 11), ("2.2", "Reduced Equilibrium Equations in Dynamic Analysis", 11),
    ("2.3", "Review of Rayleigh-Ritz Analysis", 15), ("2.4", "Static Condensation", 18),
    ("2.5", "Component Mode Synthesis", 22), ("2.6", "Super-Finite Element Technique", 27),
    ("2.6.1", "Reduction of Static Equilibrium Equations", 28),
    ("2.6.2", "Reduction of Dynamic Equilibrium Equations", 29),
    ("2.7", "Concluding Remarks", 31),
    ("3.1", "Introduction", 34), ("3.2", "Numerical Considerations for the Reduction Procedure", 36),
    ("3.2.1", "Block elimination", 38), ("3.2.2", "Step elimination", 40),
    ("3.2.3", "Comparison of the two procedures", 42), ("3.3", "The Multilevel Growth Scheme", 45),
    ("3.3.1", "General scheme", 45), ("3.3.2", "Description of the suggested scheme", 46),
    ("3.3.2.1", "Level zero", 47), ("3.3.2.2", "Level one", 48), ("3.3.2.3", "Level two", 49),
    ("3.3.2.4", "Level three", 50), ("3.3.2.5", "Level four", 52),
    ("3.4", "Stress Recovery", 53), ("3.5", "Storage Scheme", 57),
    ("3.6", "Discussion and Concluding Remarks", 58),
    ("4.1", "Introduction", 74), ("4.2", "Plate Bending Vibrations", 76),
    ("4.2.1", "Single panel element as cantilever plate", 77),
    ("4.2.2", "Single panel element as free-free plate", 81),
    ("4.2.3", "Assembly of panel elements as cantilever plate", 82),
    ("4.3", "Structural Problems in Membrane Action", 83),
    ("4.3.1", "Single bay shear wall with varied floor mass intensity", 84),
    ("4.3.2", "Free vibration of a coupled shear wall", 87),
    ("4.3.3", "Static analysis of a coupled shear wall", 89),
    ("4.3.4", "Stress recovery for cantilever beam", 90), ("4.4", "Summary", 91),
    ("5.1", "Introduction", 116), ("5.2", "Components of Panel Structures", 120),
    ("5.2.1", "Overall structural functioning", 120), ("5.2.2", "Panels", 122),
    ("5.2.3", "Joints", 122), ("5.3", "Description of Structure and Analytic Considerations", 124),
    ("5.3.1", "Geometric and material properties", 124),
    ("5.3.2", "Connector model and connector stiffnesses", 125),
    ("5.3.3", "Summary of assumptions", 127), ("5.3.4", "Response spectrum analysis", 129),
    ("5.4", "Parametric Investigation of Dynamic Behaviour", 135),
    ("5.4.1", "Effect of uniform connector shear stiffness", 137),
    ("5.4.1.1", "Overall structural response", 138), ("5.4.1.2", "Forces in connectors", 141),
    ("5.4.1.3", "Stresses in horizontal joints", 142), ("5.4.1.4", "Final remarks", 144),
    ("5.4.2", "Effect of irregular distribution of connector shear stiffness, including monolithic storeys", 146),
    ("5.4.2.1", "Non-uniform distribution of connector stiffness", 147),
    ("5.4.2.2", "Monolithic storeys", 148),
    ("5.4.2.3", "Connector forces in structures with monolithic storeys", 151),
    ("5.4.2.4", "Transition in stiffness", 152), ("5.4.3", "Effect of missing panels", 154),
    ("5.4.3.1", "Connector forces", 156), ("5.4.3.2", "Final remarks", 158),
    ("5.4.4", "Asymmetric floor mass distribution", 158), ("5.4.5", "Connector axial stiffness", 160),
    ("5.4.6", "Comparison with code static loading", 162),
    ("5.4.7", "Extension to non linear analysis", 167), ("5.5", "Summary of Results", 170),
]


def index_of(page_map: dict, printed: int) -> int:
    hits = [p["index"] for p in page_map["pages"] if p["printed"] == str(printed)]
    if len(hits) != 1:
        raise SystemExit(f"printed page {printed}: expected one index, got {hits}")
    return hits[0]


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    page_map = json.loads((ROOT / "source" / "page-map.json").read_text(encoding="utf-8"))
    doc = pymupdf.open(ROOT / "source" / "Peter-Thesis.pdf")
    wanted: dict[int, list[str]] = {}
    for num, title, page in TOC:
        idx = index_of(page_map, page)
        wanted.setdefault(idx, []).append(f"{num} {title}")
        print(f"{num}\t{title}\tTOC p{page}\tindex {idx}")
    print(f"{len(TOC)} entries, {len(wanted)} distinct pages")
    order = sorted(wanted)
    for n in range(0, len(order), 2):
        tiles = []
        for idx in order[n:n + 2]:
            pix = doc[idx].get_pixmap(dpi=DPI)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            ImageDraw.Draw(img).text((4, 4), f"idx {idx}: " + " | ".join(wanted[idx])[:150], fill=(255, 0, 0))
            tiles.append(img)
        sheet = Image.new("RGB", (sum(t.width for t in tiles), tiles[0].height), "white")
        x = 0
        for t in tiles:
            sheet.paste(t, (x, 0))
            x += t.width
        sheet.save(out / f"sheet-{order[n]:03d}.png")


if __name__ == "__main__":
    main()
