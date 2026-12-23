"""
redraw.py - draws Figure 4.3 again from the numbers of Table 4.2, as converted in the master.

    python tools/redraw.py              # writes examples/fig-4-3-redrawn.svg
    python tools/redraw.py --check      # fails if that file no longer matches the table
    python tools/redraw.py --self-test

Figure 4.3 (printed p. 106) shows how a plate clamped at its lower edge bends in its four lowest
modes of vibration. Table 4.2 (p. 95) prints the same shapes as numbers, at six points of the
half plate. This drawing uses those numbers and the plate's size, 1 in. by 2 in., and nothing
read off the figure. Three things follow from that:

- straight lines join the points, where the figure has smooth curves;
- the plate's other half, and the figure's curved centre line, are left out;
- the clamped edge does not move. The table has no row for it, but its node sketch shows it held.

It needs no scan and no library. A table whose shape is not the expected one stops it.
"""
import argparse
import contextlib
import importlib.util
import io
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("validate_tables", ROOT / "tools" / "validate_tables.py")
vt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vt)

CHAPTER = ROOT / "thesis" / "04-applications.md"
OUT = ROOT / "examples" / "fig-4-3-redrawn.svg"
HEADER = ["Mode", "Node No.", "Ref. [41]", "Consistent Mass", "Lumped Mass CASE A"]
# Node number -> (x, y) in inches on the half plate, from the node sketch in Table 4.2.
NODES = {1: (0, 0.5), 2: (0, 1), 3: (0, 1.5), 4: (0, 2), 5: (0.25, 2), 6: (0.5, 2)}
MODES = 4

WIDTH, HEIGHT = 840, 1135       # the shape of the scan crop, figures/fig-4-3.png
INCH = 160                      # drawing units per inch of plate
SWING = 56                      # units right and up for a movement of 1.0 out of the plate
ORIGINS = {1: (120, 425), 2: (530, 425), 3: (120, 905), 4: (530, 905)}
INK, SOFT, PAPER = "#191919", "#666666", "#ffffff"
BLUE, ORANGE = "#257de0", "#f47230"
SERIES = (("Consistent mass", BLUE, "circle"), ("Lumped mass, case A", ORANGE, "triangle"))


class RedrawError(Exception):
    """The table is not the one this drawing expects."""


def shapes(text):
    """{mode: {node: (reference, consistent, lumped)}}, each value as the table prints it."""
    table = vt.find_table(text, "4.2")
    if table is None:
        raise RedrawError("no TABLE 4.2 in the chapter")
    if table["header"] != HEADER:
        raise RedrawError(f"TABLE 4.2 has the columns {table['header']}")
    rows, size = table["rows"], len(NODES)
    if len(rows) != MODES * size:
        raise RedrawError(f"TABLE 4.2 has {len(rows)} rows, not {MODES * size}")
    out = {}
    for mode in range(1, MODES + 1):
        block = rows[(mode - 1) * size:mode * size]
        if any(len(r) != len(HEADER) for r in block):
            raise RedrawError(f"mode {mode}: a row has the wrong number of cells")
        if [r[0] for r in block if r[0]] != [str(mode)]:
            raise RedrawError(f"mode {mode}: its rows are not labelled {mode}, once")
        if [r[1] for r in block] != [str(n) for n in NODES]:
            raise RedrawError(f"mode {mode}: its nodes are not 1 to {size}, in order")
        for r in block:
            for cell in r[2:]:
                if not vt.NUMBER.fullmatch(cell) or abs(float(cell)) > 1:
                    raise RedrawError(f"mode {mode}, node {r[1]}: {cell!r} is not between -1 and 1")
        out[mode] = {int(r[1]): tuple(r[2:]) for r in block}
    return out


def place(mode, node, value):
    """Where a node goes on the page when it has moved by value, straight out of the plate."""
    (ox, oy), (x, y) = ORIGINS[mode], NODES[node]
    return ox + x * INCH + value * SWING, oy - y * INCH - value * SWING


def label(x, y, text, size=17, fill=INK, anchor="start"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}">{text}</text>')


def line(points, stroke, width, dash=""):
    dash = f' stroke-dasharray="{dash}"' if dash else ""
    at = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return (f'<polyline points="{at}" fill="none" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-linejoin="round" stroke-linecap="round"{dash}/>')


def mark(kind, x, y, color, tip=""):
    tip = f"<title>{tip}</title>" if tip else ""
    look = f'fill="none" pointer-events="all" stroke="{color}" stroke-width="2.5"'
    if kind == "circle":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.5" {look}>{tip}</circle>'
    corners = f"{x:.1f},{y - 9:.1f} {x + 8:.1f},{y + 5:.1f} {x - 8:.1f},{y + 5:.1f}"
    return f'<polygon points="{corners}" stroke-linejoin="round" {look}>{tip}</polygon>'


def panel(mode, nodes):
    """One mode: the plate at rest, the reference shape, then the two models' points."""
    ox, oy = ORIGINS[mode]
    side = [(ox, oy)] + [(ox + NODES[n][0] * INCH, oy - NODES[n][1] * INCH) for n in NODES]
    out = [label(ox - 50, oy - 2 * INCH - 75, f"Mode {mode}", 21),
           line(side + [(ox + INCH / 2, oy), (ox, oy)], SOFT, 1.2, "5 5")]
    for n in NODES:
        rest = place(mode, n, 0)
        out.append(line([rest, place(mode, n, float(nodes[n][0]))], SOFT, 0.8))
    tip = ", ".join(f"node {n}: {nodes[n][0]}" for n in NODES)
    out.append(f"<g><title>Mode {mode}, reference [41], {tip}</title>"
               + line([(ox, oy)] + [place(mode, n, float(nodes[n][0])) for n in NODES], INK, 2.5) + "</g>")
    out.append(line([(ox - 12, oy), (ox + INCH / 2 + 12, oy)], INK, 4))
    for col, (name, color, kind) in enumerate(SERIES, 1):
        for n in NODES:
            x, y = place(mode, n, float(nodes[n][col]))
            out.append(mark(kind, x, y, color, f"Mode {mode}, node {n}, {name}: {nodes[n][col]}"))
    return out


def render(modes):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
           f'width="{WIDTH}" height="{HEIGHT}" font-family="Helvetica, Arial, sans-serif" role="img">',
           "<title>Figure 4.3 redrawn from the numbers of Table 4.2</title>",
           "<desc>The four lowest mode shapes of a plate clamped at its lower edge, at six points "
           "of its left half: the reference solution, the consistent mass model and the lumped "
           "mass model. Every value is in Table 4.2.</desc>",
           f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{PAPER}"/>']
    for mode, nodes in modes.items():
        out += panel(mode, nodes)
    ox, oy = ORIGINS[1]
    out += [line([(ox - 50, oy), (ox - 50, oy - 2 * INCH)], SOFT, 1),
            label(ox - 58, oy - INCH, "2 in.", 17, SOFT, "end"),
            label(ox + INCH / 4, oy + 28, "0.5 in.", 17, SOFT, "middle")]
    y = 985
    out += [line([(70, y), (110, y)], INK, 2.5), label(120, y + 6, "Reference [41]")]
    for x, (name, color, kind) in zip((290, 500), SERIES):
        out += [mark(kind, x, y, color), label(x + 16, y + 6, name)]
    out += [line([(70, y + 36), (110, y + 36)], SOFT, 1.2, "5 5"),
            label(120, y + 42, "Left half of the plate at rest; the thick edge is clamped")]
    out += [label(70, y + 82, "Drawn from the numbers printed in Table 4.2 (p. 95). "
                  "Straight lines join the points.", 15, SOFT),
            label(70, y + 104, "Movement is out of the plate; the largest in each shape is 1.", 15, SOFT),
            "</svg>"]
    return "\n".join(out) + "\n"


def check(path, svg):
    same = path.is_file() and path.read_text(encoding="utf-8") == svg
    print("clean" if same else f"{path.name} does not match TABLE 4.2: run python tools/redraw.py")
    return 0 if same else 1


def self_check():
    """Plants one fault at a time in the real table. Returns the cases that went wrong."""
    text, bad = CHAPTER.read_text(encoding="utf-8"), []
    good = render(shapes(text))
    got = shapes(text)[3][2]
    if got != ("0.758", "0.803", "1.0"):
        bad.append(f"mode 3, node 2 reads {got}")
    if place(1, 6, 0.5) != (228, 77):
        bad.append(f"node 6 moved by a half lands at {place(1, 6, 0.5)}")
    row = "|  | 2 | 0.758 | 0.803 | 1.0 |"

    def swap(new):
        if text.count(row) != 1:
            raise RedrawError("the self-test's row is not in the chapter once")
        return text.replace(row, new)

    for col, new in enumerate(("0.757 | 0.803 | 1.0", "0.758 | 0.804 | 1.0", "0.758 | 0.803 | 0.999")):
        if render(shapes(swap(f"|  | 2 | {new} |"))) == good:
            bad.append(f"a changed digit in number column {col + 1} left the drawing the same")
    for name, new, says in (
            ("a missing row", None, "23 rows"),
            ("nodes out of order", row.replace("| 2 |", "| 3 |"), "its nodes are not"),
            ("a second mode label", row.replace("|  |", "| 3 |"), "not labelled"),
            ("a short row", row.replace(" 1.0 |", ""), "wrong number of cells"),
            ("a word for a number", row.replace("0.803", "none"), "not between"),
            ("a word in the first number column", row.replace("0.758", "none"), "not between"),
            ("a number above 1", row.replace("0.803", "1.803"), "not between"),
            ("a lost decimal point", row.replace("0.803", "803"), "not between")):
        broken = text.replace(row + "\n", "") if new is None else swap(new)
        bad += refusal(name, broken, says)
    bad += refusal("no table", text.replace("TABLE 4.2 ", "TABLE 4.0 "), "no TABLE 4.2")
    bad += refusal("a changed column", text.replace("Mass CASE A |\n", "Mass CASE B |\n"), "has the columns")
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        path = Path(tmp) / "drawing.svg"
        missing = check(path, good)
        path.write_text(good, encoding="utf-8", newline="\n")
        if (missing, check(path, good), check(path, good + " ")) != (1, 0, 1):
            bad.append("--check does not tell a missing or old drawing from a current one")
        path.write_text("no table here", encoding="utf-8")
        with mock.patch.object(sys.modules[__name__], "CHAPTER", path):
            if main(["--check"]) != 1:
                bad.append("--check does not fail on a chapter with no TABLE 4.2")
    return bad


def refusal(name, text, says):
    try:
        shapes(text)
    except RedrawError as e:
        return [] if says in str(e) else [f"{name}: refused, but it says: {e}"]
    return [f"{name}: not refused"]


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="compare the committed drawing, write nothing")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args(argv)
    try:
        if args.self_test:
            bad = self_check()
            print("\n".join(bad) if bad else "self-test passed")
            return 1 if bad else 0
        svg = render(shapes(CHAPTER.read_text(encoding="utf-8")))
    except RedrawError as e:
        print(f"redraw.py: {e}")
        return 1
    if args.check:
        return check(OUT, svg)
    OUT.write_text(svg, encoding="utf-8", newline="\n")
    print(f"wrote examples/{OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
