"""
measure.py - measure the finite-element sketches in the scan, and check the models against it.

The six models in elements/ were measured by hand from the 300 DPI scan (see the comments in
tools/digitize.py). This script repeats that measurement from the PDF, so the numbers are
reproducible and a model that drifts from the scan fails a check.

    python tools/measure.py                 # print what the scan measures, per model
    python tools/measure.py --check         # compare each model with the scan; exit 1 on a mismatch
    python tools/measure.py --check --elements DIR   # check the models in another folder
    python tools/measure.py --check --json  # the same checks and exit code, as JSON
    python tools/measure.py --self-test     # the fail-closed self-test only; needs no scan

Needs source/Peter-Thesis.pdf (run `python tools/fetch_scan.py`), PyMuPDF, NumPy and Pillow
(pip install --only-binary=:all: --require-hashes -r tools/requirements.txt). Every run starts
with the self-test, which needs only NumPy.

The rule is the one tools/digitize.py states:

- Render the page at 300 DPI. Line positions are the centres of the dark rows (or columns);
  node positions are the centroids of the filled dots.
- 1 unit = the distance between the outermost bottom-edge node centroids, divided by the
  number of gaps between them.
- Heights run from the centre of the bottom edge; x runs from the leftmost bottom-edge node.
- Each value is rounded to the nearest 0.05.

How --check decides, per value:

- A height (any y: lines, line ends, nodes, marks, the axis sign) passes when the model value
  is within half a rounding step (0.025) plus SLACK_PX pixels of the measurement. The pixel
  slack is measurement noise: the hand measurement behind the models and this script place the
  same line 1 to 2 px apart. A value that passes only on the slack is printed as a note.
- An x position or a dimension tick passes within LOCATE_TOL (0.15 unit). The sketches are
  hand-drawn: the models put nodes and inner lines on the even divisions the drawing intends,
  and the scan's dots sit up to 0.12 unit off them. A tick says which line a dimension ends on.
- Counts must match exactly: lines, nodes, ticks. Line styles (solid or dashed) must match.
- Every PNG in figures/ must have an entry in CROPS, and be the exact pixels of that region.
- Every model in the folder marked "verified": true must have a measurement here.
- Open circles match both ways: one in the model but not the scan fails, and so does one in
  the scan but not the model.
- Every model's generated files are what tools/digitize.py makes (tag `regen`): its JSON and SVG
  byte for byte (a CRLF checkout is read as LF), its preview PNG pixel for pixel except inside
  the label boxes, since fonts differ from machine to machine. A line edited by hand in the
  preview, outside a label, fails; a hand edit hidden under a label box does not. Every JSON in
  the folder needs a model in digitize.py, and every model there needs its three files.

What is checked, per model: every horizontal line (outline edges, mesh and coupling lines, and
region edges), every vertical line with its span, every node, the open-circle marks, the axis
sign, and the B1/B2 band-height dimensions of FIG. 3.4(a). What is not checked: text (node
numbers, region labels, type codes, NCOPL values; those are a reading, not a measurement), the
horizontal extent of lines, and the drawing offsets of dimension lines and the repeated XL
dimension, which are representation choices. Design: docs/design/thesis-digitization/validation.md.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "source" / "Peter-Thesis.pdf"
ELEMENTS = ROOT / "elements"
FIGURES = ROOT / "figures"

DPI = 300
INK = 128            # a pixel darker than this is ink
STEP = 0.05          # the rounding rule
SLACK_PX = 2         # measurement noise: two careful readings of one line differ by 1 to 2 px
LOCATE_TOL = 0.15    # x positions and dimension ticks: hand-drawn, placed on an intended division
DOT_RADIUS = 6       # erosion radius: removes the ~8 px lines, keeps the ~20 px dots
LINE_FILL = 0.25     # a row (column) is part of a line when its longest ink run is this share of the span

# Each ground-truth crop in figures/ is an exact pixel region of one page rendered at 300 DPI:
# (PDF index, left, top, width, height). The size is pinned here, not read from the PNG, so a
# crop that was clipped or replaced fails the check.
CROPS = {
    "fig-3-4": (90, 127, 891, 2244, 1485),      # printed p. 68
    "table-4-4": (120, 331, 478, 1938, 2119),   # printed p. 97
}

# Where each model's sketch sits inside its crop, in crop pixels: (left, top, right, bottom).
# "dims" is the band to the right of a FIG. 3.4(a) primitive that holds its B1/B2 dimension
# ticks; "axes" is the region of the x/y axis sign in FIG. 3.4(b).
SKETCHES = {
    "fig-3-4-a-type-2": {"crop": "fig-3-4", "box": (505, 225, 850, 360),
                         "dims": (857, 225, 935, 360)},
    "fig-3-4-a-type-100": {"crop": "fig-3-4", "box": (505, 370, 850, 510),
                           "dims": (857, 370, 935, 510)},
    "fig-3-4-a-type-210": {"crop": "fig-3-4", "box": (505, 520, 850, 810),
                           "dims": (857, 520, 935, 700)},
    "fig-3-4-b": {"crop": "fig-3-4", "box": (1170, 235, 1494, 640),
                  "axes": (1615, 540, 1712, 645)},
    "elem-100-101-2": {"crop": "table-4-4", "box": (262, 715, 512, 1185)},
    "elem-3-100-110-110-1-2-2": {"crop": "table-4-4", "box": (255, 1400, 510, 1865)},
}


# Model fields. MEASURED fields are checked against the scan. NOT_MEASURED fields are text
# read off the page, bookkeeping, or a representation choice. Any other field fails the check,
# so a new kind of geometry cannot be marked verified without a measurement for it.
MEASURED = {"outline", "regions", "mesh_lines", "nodes", "marks", "axes", "dimensions"}
NOT_MEASURED = {"id", "kind", "type_code", "title", "source", "coordinate_system", "supports",
                "coupling", "band_height", "width_symbol", "semantics_note", "verified"}
FEATURE_FIELDS = {  # within a measured feature: geometry plus its text label or meaning
    "nodes": {"id", "x", "y", "support", "label"},
    "mesh_lines": {"from", "to", "style", "label"},
    "regions": {"bbox", "mesh", "label"},
    "marks": {"shape", "at", "meaning"},
    "dimensions": {"label", "from", "to"},
}

# ----------------------------------------------------------------------------
# Image plumbing: NumPy, PyMuPDF and Pillow only, all pinned in tools/requirements.txt.
# ----------------------------------------------------------------------------
def render_crop(name, doc):
    """The crop, rendered fresh from the PDF, as a 2-D uint8 array."""
    import pymupdf
    index, left, top, width, height = CROPS[name]
    pix = doc[index].get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
    page = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
    return page[top:top + height, left:left + width]


def crop_matches_png(name, crop):
    from PIL import Image
    committed = np.array(Image.open(FIGURES / f"{name}.png").convert("L"))
    return committed.shape == crop.shape and bool((committed == crop).all())


def _disk(r):
    ys, xs = np.mgrid[-r:r + 1, -r:r + 1]
    return [(dy, dx) for dy, dx in zip(ys.ravel(), xs.ravel()) if dy * dy + dx * dx <= r * r]


def _shift(a, dy, dx):
    out = np.zeros_like(a)
    h, w = a.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = \
        a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def erode(a, r):
    out = np.ones_like(a)
    for dy, dx in _disk(r):
        out &= _shift(a, dy, dx)
    return out


def dilate(a, r):
    out = np.zeros_like(a)
    for dy, dx in _disk(r):
        out |= _shift(a, dy, dx)
    return out


def components(a):
    """Connected components (8-neighbour) of a boolean array, as lists of (y, x)."""
    seen = np.zeros_like(a)
    found = []
    for y, x in zip(*np.nonzero(a)):
        if seen[y, x]:
            continue
        stack, pixels = [(y, x)], []
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            pixels.append((cy, cx))
            for ny in (cy - 1, cy, cy + 1):
                for nx in (cx - 1, cx, cx + 1):
                    if (0 <= ny < a.shape[0] and 0 <= nx < a.shape[1]
                            and a[ny, nx] and not seen[ny, nx]):
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        found.append(np.array(pixels))
    return found


def _runs(mask):
    """(start, end) index pairs of the True runs in a 1-D mask, end exclusive."""
    edges = np.diff(np.concatenate([[0], mask.astype(np.int8), [0]]))
    return list(zip(np.nonzero(edges == 1)[0], np.nonzero(edges == -1)[0]))


# ----------------------------------------------------------------------------
# Measurement, in pixels of the crop
# ----------------------------------------------------------------------------
def find_dots(ink):
    """Filled node dots: what survives an opening that wipes out the lines.

    A dot's x is the centroid of its upper cap only. In TABLE 4.4 the support hatching is
    drawn into the bottom dots, below and to the left, and would pull a whole-blob centroid
    a few pixels off; the cap above the line is clean.
    """
    opened = dilate(erode(ink, DOT_RADIUS), DOT_RADIUS)
    dots = []
    for comp in components(opened):
        if len(comp) >= 150:                         # a dot is ~300 px; this drops specks
            ys, xs = comp[:, 0], comp[:, 1]
            cap = ys <= ys.min() + 2 * DOT_RADIUS
            dots.append((xs[cap].mean(), ys.mean()))
    return dots, opened


def find_lines(ink, axis, lo, hi, full=None):
    """Lines running along `axis` (0 = horizontal, in rows; 1 = vertical, in columns).

    A row (column) belongs to a line when, inside the window lo..hi along the line, its
    longest ink run covers LINE_FILL of the window or its ink covers most of it (a dashed
    line). The window keeps labels beside an element out. The line's extent and its style
    are then read from `full` (default `ink`) across the whole region, allowing dash gaps.
    Returns [{"centre", "s", "e", "solid"}] in pixels of the region.
    """
    sub = ink[:, lo:hi] if axis == 0 else ink[lo:hi, :].T
    whole = ink if full is None else full
    whole = whole if axis == 0 else whole.T
    longest = np.array([max((e - s for s, e in _runs(r)), default=0) for r in sub])
    filled = sub.sum(axis=1)
    span = hi - lo
    is_line = (longest >= LINE_FILL * span) | (filled >= 0.55 * span)
    lines = []
    for s, e in _runs(is_line):
        weights = filled[s:e].astype(float)
        centre = float((np.arange(s, e) * weights).sum() / weights.sum())
        runs = _runs(whole[s:e].any(axis=0))
        merged = []                                  # join dashes: gaps of up to 25 px
        for rs, re_ in runs:
            if merged and rs - merged[-1][1] <= 25:
                merged[-1] = (merged[-1][0], re_)
            else:
                merged.append((rs, re_))
        inside = [m for m in merged if m[1] > lo and m[0] < hi] or merged
        start, end = max(inside, key=lambda r: r[1] - r[0])
        solid = max(r1 - r0 for r0, r1 in runs if start <= r0 < end) >= 0.8 * (end - start)
        lines.append({"centre": centre, "s": float(start), "e": float(end - 1),
                      "solid": bool(solid)})
    return lines


def _snap(px, centres, reach=15, beyond=30):
    """A line that ends on another line ends at that line's centre.

    Past the outermost lines the reach is longer: support hatching and specks touch the
    corners there, and no vertical in these sketches runs on past an element's outer edge.
    """
    lo, hi = min(centres), max(centres)
    if px < lo and lo - px <= beyond:
        return lo
    if px > hi and px - hi <= beyond:
        return hi
    near = [c for c in centres if abs(c - px) <= reach]
    return min(near, key=lambda c: abs(c - px)) if near else px


def measure(crop, spec):
    left, top, right, bottom = spec["box"]
    ink = crop[top:bottom, left:right] < INK
    dots, opened = find_dots(ink)
    if len(dots) < 2:
        raise RuntimeError("fewer than two node dots found")
    base_y = max(y for _, y in dots)
    bottom_row = sorted(x for x, y in dots if base_y - y < 15)
    x0, x1 = bottom_row[0], bottom_row[-1]
    gaps = len(bottom_row) - 1
    unit = (x1 - x0) / gaps
    lines_ink = ink & ~dilate(opened, 2)
    inset = int(unit * 0.3)
    horiz = find_lines(lines_ink, 0, int(x0) + inset, int(x1) - inset, full=ink)
    # the bottom edge: the horizontal line nearest the bottom-row dots
    base = min(horiz, key=lambda h: abs(h["centre"] - base_y))["centre"]
    top_line = min(h["centre"] for h in horiz)
    vert = find_lines(lines_ink, 1, int(top_line) + inset, int(base) - inset, full=ink)
    centres = [h["centre"] for h in horiz]
    for v in vert:
        v["s"], v["e"] = _snap(v["s"], centres), _snap(v["e"], centres)

    def hx(px):
        return (px - x0) / unit

    def hy(py):
        return (base - py) / unit

    out = {
        "unit_px": unit,
        "base_px": base,
        "horizontal": [{"y": hy(h["centre"]), "from_x": hx(h["s"]), "to_x": hx(h["e"]),
                        "style": "solid" if h["solid"] else "dashed"} for h in horiz],
        "vertical": [{"x": hx(v["centre"]), "from_y": hy(v["e"]), "to_y": hy(v["s"]),
                      "style": "solid" if v["solid"] else "dashed"} for v in vert],
        "nodes": sorted(({"x": hx(x), "y": hy(y)} for x, y in dots),
                        key=lambda n: (round(n["y"], 1), n["x"])),
    }
    # open circles: a small ring of ink, hollow in the middle, away from lines and dots
    rest = lines_ink.copy()
    for h in horiz:
        c = int(round(h["centre"]))
        rest[max(c - 7, 0):c + 8, :] = False
    for v in vert:
        c = int(round(v["centre"]))
        rest[:, max(c - 7, 0):c + 8] = False
    marks = []
    for comp in components(rest):
        ys, xs = comp[:, 0], comp[:, 1]
        h_, w_ = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
        cy, cx = int(round(ys.mean())), int(round(xs.mean()))
        if 8 <= h_ <= 30 and 8 <= w_ <= 30 and not rest[cy, cx]:
            marks.append({"x": hx(xs.mean()), "y": hy(ys.mean())})
    out["marks"] = marks

    if "dims" in spec:
        dl, dt, dr, db = spec["dims"]
        dink = crop[dt:db, dl:dr] < INK
        ticks = find_lines(dink, 0, 0, dr - dl)
        out["dimension_ticks"] = sorted(hy(t["centre"] + dt - top) for t in ticks)
    if "axes" in spec:
        al, at, ar, ab = spec["axes"]
        aink = crop[at:ab, al:ar] < INK
        h = max(find_lines(aink, 0, 0, ar - al), key=lambda l: l["e"] - l["s"])
        v = max(find_lines(aink, 1, 0, ab - at), key=lambda l: l["e"] - l["s"])
        corner_x, corner_y = v["centre"] + al - left, h["centre"] + at - top
        out["axes"] = {"at": [round(float(hx(corner_x)), 3), round(float(hy(corner_y)), 3)],
                       "arms": [round(float((h["e"] + al - left - corner_x) / unit), 3),
                                round(float((corner_y - (v["s"] + at - top)) / unit), 3)]}
    return out


# ----------------------------------------------------------------------------
# Comparison with a model
# ----------------------------------------------------------------------------
def expected(model):
    """What the model says the scan should show: horizontal lines, vertical lines, dimensions."""
    outline = model["outline"]
    ys = sorted({p[1] for p in outline})
    xs = sorted({p[0] for p in outline})
    horiz = {y: "solid" for y in ys}
    for ln in model.get("mesh_lines", []):
        if ln["from"][1] == ln["to"][1]:
            horiz[ln["from"][1]] = ln.get("style", "solid")
    # A region's top and bottom must be lines in the scan too: a region edge with no line
    # under it becomes one more expected line than the scan has.
    for r in model.get("regions", []):
        for y in (r["bbox"][1], r["bbox"][3]):
            horiz.setdefault(y, "solid")
    vert = [{"x": x, "from_y": ys[0], "to_y": ys[-1], "style": "solid"} for x in xs]
    vert += [{"x": ln["from"][0], "from_y": min(ln["from"][1], ln["to"][1]),
              "to_y": max(ln["from"][1], ln["to"][1]), "style": ln.get("style", "solid")}
             for ln in model.get("mesh_lines", []) if ln["from"][0] == ln["to"][0]]
    dims = sorted({v for d in model.get("dimensions", []) if d["from"][0] == d["to"][0]
                   for v in (d["from"][1], d["to"][1])})
    return sorted(horiz.items()), sorted(vert, key=lambda v: v["x"]), dims


def compare(model, got):
    """A list of (quantity, model value, measured value, ok).

    A height passes when the model value is the measured one rounded to the nearest STEP,
    give or take SLACK_PX of measurement noise. An x position or a dimension tick passes when
    it is within LOCATE_TOL of the model.
    """
    tol = STEP / 2 + SLACK_PX / got["unit_px"]
    rows = []

    def height(q, want, have):
        ok = abs(have - want) <= tol
        # Note it for line heights only: a node's dot is drawn less exactly than its line,
        # and the line already carries the height.
        if ok and q.startswith("horizontal") and abs(round(have / STEP) * STEP - want) > 1e-9:
            q += f" (rounds to {round(have / STEP) * STEP:.2f}; passes on the {SLACK_PX} px slack)"
        rows.append((q, want, have, ok))

    def place(q, want, have):
        rows.append((q, want, have, abs(have - want) <= LOCATE_TOL))

    # Fail closed: a model field this script neither measures nor knows to be text or
    # representation is geometry nobody checked.
    for key in sorted(set(model) - MEASURED - NOT_MEASURED):
        rows.append((f"field {key!r} is not measured by tools/measure.py", "measured", None, False))
    for key, allowed in FEATURE_FIELDS.items():
        for item in model.get(key, []):
            for field in sorted(set(item) - allowed):
                rows.append((f"{key} field {field!r} is not measured", "measured", None, False))

    horiz, vert, dims = expected(model)
    mh = sorted(got["horizontal"], key=lambda h: h["y"])
    if len(mh) != len(horiz):
        rows.append(("horizontal lines (count)", len(horiz), len(mh), False))
    for (want, style), have in zip(horiz, mh):
        height(f"horizontal line at y={want}", want, have["y"])
        rows.append((f"horizontal line at y={want} style", style, have["style"],
                     style == have["style"]))
    mv = sorted(got["vertical"], key=lambda v: v["x"])
    if len(mv) != len(vert):
        rows.append(("vertical lines (count)", len(vert), len(mv), False))
    for want, have in zip(vert, mv):
        q = f"vertical line at x={want['x']}"
        place(q, want["x"], have["x"])
        height(q + " bottom", want["from_y"], have["from_y"])
        height(q + " top", want["to_y"], have["to_y"])
        rows.append((q + " style", want["style"], have["style"], want["style"] == have["style"]))
    nodes = [(n["x"], n["y"]) for n in model["nodes"]]
    free = [(n["x"], n["y"]) for n in got["nodes"]]
    if len(nodes) != len(free):
        rows.append(("nodes (count)", len(nodes), len(free), False))
    for x, y in sorted(nodes, key=lambda p: (p[1], p[0])):
        if not free:
            rows.append((f"node ({x}, {y})", (x, y), None, False))
            continue
        best = min(free, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
        free.remove(best)
        height(f"node ({x}, {y}) y", y, best[1])
        place(f"node ({x}, {y}) x", x, best[0])
    # Open circles, matched both ways: a model mark the scan lacks fails, and so does a scan
    # mark the model lacks.
    free_marks = list(got["marks"])
    for mk in model.get("marks", []):
        x, y = mk["at"]
        near = [m for m in free_marks if abs(m["x"] - x) < 0.5 and abs(m["y"] - y) < 0.5]
        if not near:  # guard: mark-missing
            rows.append((f"mark-missing: model mark at ({x}, {y}) is not in the scan",
                         (x, y), None, False))
            continue
        m = min(near, key=lambda m: (m["x"] - x) ** 2 + (m["y"] - y) ** 2)
        free_marks.remove(m)
        height(f"mark at ({x}, {y}) x", x, m["x"])
        height(f"mark at ({x}, {y}) y", y, m["y"])
    for m in free_marks:  # guard: mark-extra
        rows.append((f"mark-extra: the scan has an open circle at ({m['x']:.2f}, {m['y']:.2f}) "
                     "that the model lacks", None, (m["x"], m["y"]), False))
    if "dimension_ticks" in got:
        have = got["dimension_ticks"]
        if len(have) != len(dims):
            rows.append(("dimension ticks (count)", len(dims), len(have), False))
        for want, h in zip(dims, have):
            place(f"dimension tick at y={want}", want, h)
    if "axes" in got or "axes" in model:
        if "axes" not in model or "axes" not in got:
            rows.append(("axis sign", model.get("axes"), got.get("axes"), False))
        else:
            for part in ("at", "arms"):
                for i, axis in enumerate("xy"):
                    height(f"axes {part} {axis}", model["axes"][part][i], got["axes"][part][i])
    return rows


def _digitize():
    """tools/digitize.py as a module. Importing it writes nothing (its writing is under main)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("digitize", Path(__file__).with_name("digitize.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fmt(v):
    if isinstance(v, float):
        return f"{v:.3f}"
    if isinstance(v, tuple):
        return "(" + ", ".join(_fmt(x) for x in v) + ")"
    return str(v)


# ----------------------------------------------------------------------------
# The verdict: pure functions of the measurements and the files, so the self-test can drive
# them without the scan, and the output format can never change what is checked.
# ----------------------------------------------------------------------------
def regen_failures(generated, committed):
    """Compare what tools/digitize.py makes with the files on disk.

    generated: {model id: {"json": str, "svg": str, "preview": RGB array, "boxes": [(x0, y0,
    x1, y1), ...]}}. committed: {model id: {"json": bytes or None, "svg": bytes or None,
    "preview": RGB array or None}}, for every JSON in the folder. Pure NumPy, so the self-test
    can drive it. A file name (never a path) is in each failure line.
    """
    fails = []
    for mid in sorted(set(generated) | set(committed)):
        if mid not in generated:  # guard: regen-no-model
            fails.append(f"regen: {mid}.json has no model in tools/digitize.py, so nothing "
                         "can regenerate it")
            continue
        if mid not in committed:  # guard: regen-no-files
            fails.append(f"regen: {mid} is a model in tools/digitize.py with no {mid}.json "
                         "in the elements folder")
            continue
        want, have = generated[mid], committed[mid]
        for kind in ("json", "svg"):
            name = f"{mid}.{kind}"
            raw = have[kind]
            if raw is None:  # guard: regen-missing
                fails.append(f"regen: {name} is missing; tools/digitize.py makes it")
            elif raw.replace(b"\r\n", b"\n") != want[kind].encode("utf-8"):  # guard: regen-text
                fails.append(f"regen: {name} differs from what tools/digitize.py makes; "
                             "regenerate it, never hand-edit it")
        name = f"{mid}.preview.png"
        img, new = have["preview"], want["preview"]
        if img is None:  # guard: regen-missing
            fails.append(f"regen: {name} is missing; tools/digitize.py makes it")
        elif img.shape != new.shape:  # guard: regen-pixels
            fails.append(f"regen: {name} is {img.shape[1]}x{img.shape[0]} px, "
                         f"tools/digitize.py makes {new.shape[1]}x{new.shape[0]}")
        else:
            diff = (img != new).any(axis=2)
            for x0, y0, x1, y1 in want["boxes"]:  # labels: glyphs differ across fonts
                diff[max(int(y0), 0):max(int(y1) + 1, 0), max(int(x0), 0):max(int(x1) + 1, 0)] = False
            if diff.any():  # guard: regen-pixels
                fails.append(f"regen: {name} differs from what tools/digitize.py makes in "
                             f"{int(diff.sum())} px outside the labels; regenerate it, never "
                             "hand-edit it")
    return fails


def evaluate(models, measured, figure_names, crop_ok, regen=None):
    """Every check, in one place.

    models: {model id: model dict} for every JSON file in the elements folder.
    measured: {model id: measure() result} for every entry in SKETCHES.
    figure_names: the stems of every PNG in figures/.
    crop_ok: {crop name: True if it is the exact page region} for every entry in CROPS.
    regen: None, or (generated, committed) for regen_failures. tools/validate.py calls this
    without it, so it does not check the generated files until it passes this too.
    Returns {"checks": {model id: rows}, "failures": [line, ...]}.
    """
    checks, failures = {}, []
    for name in sorted(figure_names):
        if name not in CROPS:  # guard: uncropped-figure
            failures.append(f"uncropped-figure: figures/{name}.png has no entry in CROPS, so "
                            "nothing checks it against the scan")
    for name, ok in sorted(crop_ok.items()):
        if not ok:  # guard: crop-mismatch
            failures.append(f"crop-mismatch: figures/{name}.png is not the scan region it "
                            "claims to be")
    for model_id in sorted(set(measured) | set(models)):
        model = models.get(model_id)
        if model_id not in measured:
            if model.get("verified"):  # guard: unmeasured-verified
                failures.append(f"unmeasured-verified: {model_id} is marked verified, but "
                                "tools/measure.py has no measurement for it (add it to SKETCHES)")
            continue
        if model is None:  # guard: missing-model
            failures.append(f"missing-model: {model_id}.json is not in the elements folder")
            continue
        rows = compare(model, measured[model_id])
        checks[model_id] = rows
        failures += [f"{model_id}: {q}: model {_fmt(w)}, scan {_fmt(h)}"
                     for q, w, h, ok in rows if not ok]
    if regen is not None:
        failures += regen_failures(*regen)
    return {"checks": checks, "failures": failures}


def load_regen(elements):
    """(generated, committed) for regen_failures: every digitize.py model against the files in
    the elements folder. Needs Pillow, so only --check calls it."""
    import io
    from PIL import Image
    dg = _digitize()
    generated = {}
    for m in dg.MODELS:
        boxes = []
        img = dg.render_preview(m, text_boxes=boxes).convert("RGB")
        generated[m["id"]] = {"json": dg.json_text(m), "svg": dg.render_svg(m),
                              "preview": np.array(img), "boxes": boxes}

    def read(path):
        return path.read_bytes() if path.exists() else None
    committed = {}
    for p in sorted(elements.glob("*.json")):
        png = elements / f"{p.stem}.preview.png"
        committed[p.stem] = {
            "json": p.read_bytes(), "svg": read(elements / f"{p.stem}.svg"),
            "preview": (np.array(Image.open(io.BytesIO(png.read_bytes())).convert("RGB"))
                        if png.exists() else None)}
    return generated, committed


def finish(result, measured, as_json, verbose=False):
    """Print the verdict as text or JSON and return the exit code. Both formats print every
    check and failure, and the exit code depends only on the failures."""
    code = 1 if result["failures"] else 0  # guard: exit-on-failure
    if as_json:
        print(json.dumps({
            "clean": code == 0,
            "failures": result["failures"],
            "models": {mid: {"measured": measured.get(mid),
                             "checks": [{"quantity": q, "model": w, "scan": h, "ok": ok}
                                        for q, w, h, ok in rows]}
                       for mid, rows in result["checks"].items()},
        }, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
        return code
    for model_id, rows in result["checks"].items():
        bad = [r for r in rows if not r[3]]
        print(f"{'FAIL' if bad else 'ok  '} {model_id}: {len(rows) - len(bad)} of {len(rows)} "
              f"values match the scan (unit {measured[model_id]['unit_px']:.1f} px)")
        for q, want, have, ok in rows:
            if verbose or not ok or "slack" in q:
                print(f"     {'ok  ' if ok else 'FAIL'} {q}: model {_fmt(want)}, scan {_fmt(have)}")
    for line in result["failures"]:
        if not any(line.startswith(f"{mid}: ") for mid in result["checks"]):
            print(f"FAIL {line}")
    print("clean" if code == 0 else f"{len(result['failures'])} failure(s): the models or crops "
          "differ from the scan")
    return code


def regen_check():
    """The regen guards, on a real digitize.py model and a synthetic preview. Each case changes
    one thing in the committed files and must fail with a line naming that file (and no other)."""
    dg = _digitize()
    m = dg.MODELS[-1]
    img = np.zeros((60, 80, 3), np.uint8)
    img[10:12, 5:70] = 40  # a drawn line
    text_img = img.copy()
    text_img[30:36, 20:30] = 200  # "glyphs" inside the label box, as another font draws them
    gen = {m["id"]: {"json": dg.json_text(m), "svg": dg.render_svg(m), "preview": img,
                     "boxes": [(18, 28, 32, 40)]}}

    def committed(**change):
        base = {"json": dg.json_text(m).encode(), "svg": dg.render_svg(m).encode(),
                "preview": img.copy()}
        return {m["id"]: {**base, **change}}

    def edited(arr, y, x):
        arr = arr.copy()
        arr[y, x] = 255 - arr[y, x]
        return arr
    svg = dg.render_svg(m)

    def crlf(text):  # a Windows checkout with core.autocrlf on
        return text.replace(chr(10), chr(13) + chr(10)).encode()
    cases = [  # (case, the committed files, the file its failure must name; None = clean)
        ("clean", committed(), None),
        ("clean-crlf", committed(json=crlf(dg.json_text(m)), svg=crlf(svg)), None),
        ("clean-other-font", committed(preview=text_img), None),
        ("svg-hand-edited", committed(svg=svg.replace("<line", "<line data-x='1'", 1).encode()), "svg"),
        ("svg-one-char", committed(svg=svg[:-1].encode() + b" "), "svg"),
        ("json-stale", committed(json=dg.json_text({**m, "verified": not m["verified"]}).encode()),
         "json"),
        ("svg-missing", committed(svg=None), "svg"),
        ("preview-one-pixel", committed(preview=edited(img, 50, 70)), "preview.png"),
        ("preview-size", committed(preview=img[:, :-1]), "preview.png"),
        ("preview-missing", committed(preview=None), "preview.png"),
    ]
    for case, files, name in cases:
        found = regen_failures(gen, files)
        if name is None:
            if found:
                sys.exit(f"self-check: regen case '{case}' failed a clean tree: {found}")
            continue
        hit = [line for line in found if line.startswith("regen: ") and f"{m['id']}.{name} " in line]
        if not hit or len(found) != len(hit):
            sys.exit(f"self-check: regen case '{case}' was not caught as one failure on "
                     f"{name} (got: {found})")
    for case, g, c in (("regen-no-model", {}, committed()), ("regen-no-files", gen, {})):
        found = regen_failures(g, c)
        if len(found) != 1 or not found[0].startswith("regen: "):
            sys.exit(f"self-check: regen case '{case}' was not caught (got: {found})")
    # The verdict itself: evaluate() carries the regen failures, and a clean one adds none.
    base = dict(models={}, measured={}, figure_names=[], crop_ok={})
    if evaluate(**base, regen=(gen, committed()))["failures"]:
        sys.exit("self-check: evaluate failed a clean regen")
    if not evaluate(**base, regen=(gen, committed(svg=b"x")))["failures"]:
        sys.exit("self-check: evaluate dropped a regen failure")


def self_check():
    """Each fail-closed case must trip its own guard, with no scan needed.

    Synthetic inputs: one rectangle model and a measurement that matches it exactly. Every
    case changes one thing and must produce a failure whose tag names its guard. Deleting a
    `# guard:` line makes its case fail here.
    """
    import contextlib
    import io

    model = {"id": "t", "outline": [[0, 0], [4, 0], [4, 1.0], [0, 1.0]],
             "nodes": [{"id": 1, "x": 0, "y": 0}, {"id": 2, "x": 4, "y": 0}],
             "verified": True}
    # NumPy values, as measure() returns them, so the JSON output is tested on them too.
    got = {"unit_px": np.float64(72.0),
           "horizontal": [{"y": np.float64(0.0), "style": "solid"},
                          {"y": np.float64(1.0), "style": "solid"}],
           "vertical": [{"x": 0.0, "from_y": 0.0, "to_y": 1.0, "style": "solid"},
                        {"x": 4.0, "from_y": 0.0, "to_y": 1.0, "style": "solid"}],
           "nodes": [{"x": 0.0, "y": 0.0}, {"x": 4.0, "y": 0.0}], "marks": []}
    crop = next(iter(CROPS))
    base = dict(models={"t": model}, measured={"t": got}, figure_names=[crop],
                crop_ok={crop: True})
    clean = evaluate(**base)
    if clean["failures"]:
        sys.exit(f"self-check: the clean synthetic case failed: {clean['failures']}")
    with_mark = {**model, "marks": [{"shape": "open_circle", "at": [1.0, 0.5]}]}
    got_mark = {**got, "marks": [{"x": 1.0, "y": 0.5}]}
    # Positive case: one model circle on one scan circle is clean. This pins the matching
    # itself, so a matcher that never finds a circle fails here.
    paired = evaluate(**{**base, "models": {"t": with_mark}, "measured": {"t": got_mark}})
    if paired["failures"]:
        sys.exit(f"self-check: case 'mark-paired' (one circle on one circle) failed: "
                 f"{paired['failures']}")
    two_marks = {**model, "marks": [{"shape": "open_circle", "at": [1.0, 0.5]},
                                    {"shape": "open_circle", "at": [1.1, 0.5]}]}
    cases = [  # (case, the guard it must trip, the change from the clean base)
        ("mark-missing", "mark-missing", dict(models={"t": with_mark})),
        # One to one: two model circles cannot both claim the scan's single circle.
        ("mark-one-to-one", "mark-missing",
         dict(models={"t": two_marks}, measured={"t": got_mark})),
        ("mark-extra", "mark-extra", dict(measured={"t": got_mark})),
        ("uncropped-figure", "uncropped-figure", dict(figure_names=[crop, "fig-9-9"])),
        ("crop-mismatch", "crop-mismatch", dict(crop_ok={crop: False})),
        ("unmeasured-verified", "unmeasured-verified",
         dict(models={"t": model, "u": {**model, "id": "u"}})),
        ("missing-model", "missing-model", dict(models={})),
    ]
    for case, tag, change in cases:
        try:
            found = evaluate(**{**base, **change})["failures"]
        except Exception as err:  # a missing guard can also show up as a crash
            sys.exit(f"self-check: case '{case}' crashed instead of failing cleanly: {err!r}")
        if not any(tag + ":" in line for line in found):
            sys.exit(f"self-check: case '{case}' was accepted (failures: {found})")
        stray = [line for line in found if tag + ":" not in line]
        if stray:
            sys.exit(f"self-check: case '{case}' tripped another guard too: {stray}")
    regen_check()
    # exit-on-failure: a broken case exits 1 in both output formats, and the JSON says so.
    broken = evaluate(**{**base, "models": {"t": with_mark}})
    for as_json in (False, True):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = finish(broken, base["measured"], as_json)
        if code != 1:
            sys.exit(f"self-check: case 'exit-on-failure' (json={as_json}) exited {code}")
        if as_json and json.loads(out.getvalue())["clean"] is not False:
            sys.exit("self-check: case 'exit-on-failure' printed clean JSON for a failure")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true",
                    help="compare each model with the scan; exit 1 on any mismatch")
    ap.add_argument("--elements", type=Path, default=ELEMENTS,
                    help="folder holding the model JSON files (default: elements/)")
    ap.add_argument("--json", action="store_true",
                    help="print as JSON (with --check: every check and the verdict)")
    ap.add_argument("--self-test", action="store_true",
                    help="run only the fail-closed self-test, which needs no scan")
    ap.add_argument("-v", "--verbose", action="store_true", help="list passing values too")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    self_check()
    if args.self_test:
        print("self-test passed")
        return 0
    if not PDF.exists():
        print(f"error: {PDF.relative_to(ROOT)} is missing; run python tools/fetch_scan.py",
              file=sys.stderr)
        return 2
    import pymupdf
    doc = pymupdf.open(PDF)
    crops = {name: render_crop(name, doc) for name in CROPS}
    measured = {mid: measure(crops[spec["crop"]], spec) for mid, spec in SKETCHES.items()}

    if args.check:
        models = {p.stem: json.loads(p.read_text(encoding="utf-8"))
                  for p in sorted(args.elements.glob("*.json"))}
        result = evaluate(models, measured,
                          [p.stem for p in sorted(FIGURES.glob("*.png"))],
                          {name: crop_matches_png(name, crop) for name, crop in crops.items()},
                          regen=load_regen(args.elements))
        return finish(result, measured, args.json, args.verbose)

    if args.json:
        print(json.dumps(measured, indent=2,
                         default=lambda o: o.item() if hasattr(o, "item") else str(o)))
        return 0
    for model_id, got in measured.items():
        print(f"{model_id}: unit {got['unit_px']:.1f} px")
        for h in sorted(got["horizontal"], key=lambda h: h["y"]):
            print(f"  horizontal {h['style']:6} y={h['y']:.3f} -> {round(h['y'] / STEP) * STEP:.2f}")
        for v in sorted(got["vertical"], key=lambda v: v["x"]):
            print(f"  vertical   {v['style']:6} x={v['x']:.3f} -> {round(v['x'] / STEP) * STEP:.2f}"
                  f"  from y={v['from_y']:.3f} to y={v['to_y']:.3f}")
        for n in got["nodes"]:
            print(f"  node ({n['x']:.3f}, {n['y']:.3f})")
        for m in got["marks"]:
            print(f"  open circle ({m['x']:.3f}, {m['y']:.3f})")
        if "dimension_ticks" in got:
            print("  dimension ticks at y=" + ", ".join(f"{t:.3f}" for t in got["dimension_ticks"]))
        if "axes" in got:
            a = got["axes"]
            print(f"  axes corner ({a['at'][0]:.3f}, {a['at'][1]:.3f}) arms "
                  f"({a['arms'][0]:.3f}, {a['arms'][1]:.3f})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
