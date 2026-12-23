"""Build source/page-map.json: one entry per PDF index of source/Peter-Thesis.pdf.

The printed page numbers below were READ BY EYE from rendered pages (see
tools/montage_pagenums.py, which tiles the top-right corner of every page), not computed.
This script only expands that reading into one entry per index and refuses to write unless
the result covers every page exactly once. Edit the tables here if a re-read finds a
mistake, then re-run:  python tools/build_page_map.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "source" / "Peter-Thesis.pdf"
OUT = ROOT / "source" / "page-map.json"

# Divider and cover pages: carry no printed number.  idx -> (kind, label)
UNNUMBERED = {
    0: ("cover", "Title page"),
    3: ("divider", "Acknowledgements"),
    5: ("divider", "Table of Contents"),
    10: ("divider", "List of Tables"),
    13: ("divider", "List of Figures"),
    20: ("divider", "Chapter I"),
    31: ("divider", "Chapter II"),
    55: ("divider", "Chapter III"),
    96: ("divider", "Chapter IV"),
    139: ("divider", "Chapter V"),
    245: ("divider", "Chapter VI"),
    250: ("divider", "References"),
    259: ("divider", "Notation"),
    265: ("divider", "Appendix A"),
    270: ("divider", "Appendix B"),
    273: ("divider", "Appendix C"),
    292: ("divider", "Appendix D"),
}

# Front matter, roman numerals.  idx -> printed
ROMAN = {1: "i", 2: "ii", 4: "iii", 6: "iv", 7: "v", 8: "vi", 9: "vii", 11: "viii",
         12: "ix", 14: "x", 15: "xi", 16: "xii", 17: "xiii", 18: "xiv", 19: "xv"}

# Arabic runs: (first idx, first printed, last printed).  Each run is contiguous.
RUNS = [
    (21, 1, 10), (32, 11, 33), (56, 34, 73), (97, 74, 115), (140, 116, 220), (246, 221, 224),
    (251, 225, 231),
    (258, 233, 233),  # printed 232 is absent from the scan (references [65]-[73])
    (260, 234, 238), (266, 239, 242), (271, 243, 244), (274, 245, 262), (293, 263, 282),
]

# Sections: (first idx, last idx, name).  A divider belongs to the section it opens.
SECTIONS = [
    (0, 19, "Front matter"),
    (20, 30, "Chapter I"), (31, 54, "Chapter II"), (55, 95, "Chapter III"),
    (96, 138, "Chapter IV"), (139, 244, "Chapter V"), (245, 249, "Chapter VI"),
    (250, 258, "References"), (259, 264, "Notation"),
    (265, 269, "Appendix A"), (270, 272, "Appendix B"), (273, 291, "Appendix C"),
    (292, 312, "Appendix D"),
]
# Appendix D listing pages scanned sideways (the number stays upright at top right).
# Checked page by page at full size: 293 and 294 are upright, 295 to 312 are sideways.
ROTATED = range(295, 313)
# Appendix C pages that hold printer output, scanned upright: pp. 258, 259, 261 and 262. Their
# output is kept in a code block and checked by tools/validate_listing.py.
PRINTOUTS = (287, 288, 290, 291)


def expand_readings(roman: dict, runs: list) -> dict:
    """Expand ROMAN and RUNS into {index: printed}; fail on any index claimed twice."""
    printed = dict(roman)
    for idx, a, b in runs:
        for k in range(a, b + 1):
            at = idx + (k - a)
            if at in printed:
                sys.exit(f"claimed-twice: index {at}")
            printed[at] = str(k)
    return printed


def check(n: int, printed: dict, unnumbered: dict, sections: list, rotated: range) -> None:
    """Refuse any reading that does not cover pages 0..n-1 exactly once.

    Each `# guard:` line is one independent check. self_check() has a case that trips only
    that guard, so deleting a guard makes its case (and only its case) fail.
    """
    p_out = sorted(i for i in printed if not 0 <= i < n)
    if p_out:  # guard: printed-outside
        sys.exit(f"printed-outside: readings outside 0..{n - 1}: {p_out}")
    u_out = sorted(i for i in unnumbered if not 0 <= i < n)
    if u_out:  # guard: unnumbered-outside
        sys.exit(f"unnumbered-outside: readings outside 0..{n - 1}: {u_out}")
    both = sorted(set(printed) & set(unnumbered))
    if both:  # guard: both
        sys.exit(f"both: numbered and unnumbered: {both}")
    missing = sorted(set(range(n)) - set(printed) - set(unnumbered))
    if missing:  # guard: missing
        sys.exit(f"missing: indices with no reading: {missing}")
    if rotated and not (0 <= rotated[0] and rotated[-1] < n):  # guard: rotated-outside
        sys.exit(f"rotated-outside: ROTATED {rotated} is outside 0..{n - 1}")
    bad_range = [(a, b) for a, b, _ in sections if not (0 <= a and b < n)]
    if bad_range:  # guard: section-range
        sys.exit(f"section-range: SECTIONS outside 0..{n - 1}: {bad_range}")
    bad_order = [(a, b) for a, b, _ in sections if a > b]
    if bad_order:  # guard: section-order
        sys.exit(f"section-order: SECTIONS with first > last: {bad_order}")
    for i in range(n):
        held = [s for a, b, s in sections if a <= i <= b]
        if len(held) != 1:  # guard: section-cover
            sys.exit(f"section-cover: index {i} is in {len(held)} sections")


def self_check() -> None:
    """Each deliberately bad input must trip exactly its own guard (matched by tag)."""
    # Valid base for n = 3: 0 and 1 numbered, 2 a divider, one section, 1 and 2 sideways.
    base = dict(n=3, printed={0: "1", 1: "2"}, unnumbered={2: ("divider", "x")},
                sections=[(0, 2, "S")], rotated=range(1, 3))
    check(**base)
    cases = [
        ("printed-outside", dict(printed={0: "1", 1: "2", 3: "3"})),
        ("unnumbered-outside", dict(unnumbered={2: ("divider", "x"), 3: ("divider", "y")})),
        ("both", dict(printed={0: "1", 1: "2", 2: "3"})),
        ("missing", dict(printed={0: "1"})),
        ("rotated-outside", dict(rotated=range(1, 4))),
        ("section-range", dict(sections=[(0, 3, "S")])),
        ("section-range", dict(sections=[(-1, 2, "S")])),
        ("section-order", dict(sections=[(0, 2, "S"), (2, 1, "T")])),
        ("section-cover", dict(sections=[(0, 2, "S"), (1, 2, "T")])),
        ("section-cover", dict(sections=[(0, 1, "S")])),
    ]
    try:
        expand_readings({1: "i"}, [(1, 1, 1)])
    except SystemExit as e:
        if not str(e.code).startswith("claimed-twice:"):
            sys.exit(f"self-check: duplicate reading tripped the wrong guard: {e.code}")
    else:
        sys.exit("self-check: a duplicate reading was accepted")
    for tag, change in cases:
        try:
            check(**{**base, **change})
        except SystemExit as e:
            if not str(e.code).startswith(tag + ":"):
                sys.exit(f"self-check: case '{tag}' tripped the wrong guard: {e.code}")
        else:
            sys.exit(f"self-check: case '{tag}' was accepted")


def main() -> None:
    import pymupdf

    self_check()
    n = len(pymupdf.open(PDF))
    printed = expand_readings(ROMAN, RUNS)
    check(n, printed, UNNUMBERED, SECTIONS, ROTATED)
    pages = []
    for i in range(n):
        sec = next(s for a, b, s in SECTIONS if a <= i <= b)
        if i in UNNUMBERED:
            kind, label = UNNUMBERED[i]
            pages.append({"index": i, "printed": None, "kind": kind, "section": sec, "label": label})
        else:
            kind = "rotated_listing" if i in ROTATED else "numbered"
            pages.append({"index": i, "printed": printed[i], "kind": kind, "section": sec,
                          **({"printout": True} if i in PRINTOUTS else {})})
    spans = []
    for a, b, s in SECTIONS:
        nums = [p["printed"] for p in pages[a:b + 1] if p["printed"]]
        spans.append({"section": s, "first_index": a, "last_index": b,
                      "first_printed": nums[0], "last_printed": nums[-1]})
    doc = {"pdf": "source/Peter-Thesis.pdf", "page_count": n, "sections": spans, "pages": pages}
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, indent=1) + "\n")
    print(f"wrote {OUT.relative_to(ROOT).as_posix()}: {n} pages")


if __name__ == "__main__":
    main()
