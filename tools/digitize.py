"""
digitize.py — turn structured FE-element models into JSON, SVG and preview files.

Design: the model dicts in MODELS below are the source of truth (nodes, mesh, supports,
coupling). elements/*.json, *.svg and *.preview.png are all *generated* from them, so the
picture can never drift from the data, and none of the three is ever edited by hand.
`python tools/measure.py --check` regenerates them in memory and fails on any difference.
The PNG crops in figures/ stay as ground truth.

This is the pipeline we'd run across the thesis. Here it builds the 6 sample models.
"""
import json, os

OUT = os.path.join(os.path.dirname(__file__), "..", "elements")


# ----------------------------------------------------------------------------
# SVG renderer: model coords are y-up; SVG is y-down, so we flip.
# ----------------------------------------------------------------------------
def _bounds(m, scale, margin):
    """Shared layout maths: tight bounds + only as much padding as labels need."""
    import math
    nodes, outline, anns = m["nodes"], m["outline"], m.get("annotations", [])
    dims = m.get("dimensions", [])
    xs = [p[0] for p in outline] + [n["x"] for n in nodes]
    ys = [p[1] for p in outline] + [n["y"] for n in nodes]
    for d in dims:                                   # dimension lines sit outside the outline
        xs += [d["from"][0], d["to"][0]]; ys += [d["from"][1], d["to"][1]]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    left, right, top, bot = margin, 26, margin, margin + 26
    if any(ln.get("label") for ln in m.get("mesh_lines", [])):
        right = max(right, 150)                     # room for e.g. "NCOPL(2)=2"
    for d in dims:                                   # a vertical dimension's label sits to its right
        if d["from"][0] == d["to"][0]:
            right = max(right, (d["from"][0] - maxx) * scale + 50)
    if m.get("axes"):
        right = max(right, (m["axes"]["at"][0] + m["axes"]["arms"][0] - maxx) * scale + 30)
    for a in anns:                                   # grow only toward labels that spill out
        right = max(right, (a["at"][0] - maxx) * scale + 50)
        left = max(left, (minx - a["at"][0]) * scale + 50)
        top = max(top, (a["at"][1] - maxy) * scale + 26)
    W = (maxx - minx) * scale + left + right
    H = (maxy - miny) * scale + top + bot
    def X(x): return left + (x - minx) * scale
    def Y(y): return top + (maxy - y) * scale        # flip to y-down
    ccx = sum(p[0] for p in outline) / len(outline)
    ccy = sum(p[1] for p in outline) / len(outline)
    return W, H, X, Y, ccx, ccy, math


def render_svg(m, scale=64, margin=44):
    W, H, X, Y, ccx, ccy, math = _bounds(m, scale, margin)
    HALO = "paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round"

    def text(x, y, content, size=14, fill="#111", anchor="start"):
        return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
                f'font-weight="500" text-anchor="{anchor}" style="{HALO}">{content}</text>')

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" '
         f'viewBox="0 0 {W:.0f} {H:.0f}" font-family="sans-serif">']
    s.append(f'<rect width="{W:.0f}" height="{H:.0f}" fill="white"/>')

    pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in m["outline"])
    s.append(f'<polygon points="{pts}" fill="none" stroke="#222" stroke-width="2.5"/>')

    # mesh / coupling lines
    for ln in m.get("mesh_lines", []):
        (x0, y0), (x1, y1) = ln["from"], ln["to"]
        dash = ' stroke-dasharray="7,5"' if ln.get("style") == "dashed" else ""
        s.append(f'<line x1="{X(x0):.1f}" y1="{Y(y0):.1f}" x2="{X(x1):.1f}" y2="{Y(y1):.1f}" '
                 f'stroke="#444" stroke-width="1.4"{dash}/>')
        if ln.get("label"):
            s.append(text(X(x1) + 30, Y(y1) + 5, ln["label"], fill="#222"))

    # region labels — centred in their cell/band
    for r in m.get("regions", []):
        if not r.get("label"):
            continue
        cx = (r["bbox"][0] + r["bbox"][2]) / 2
        cy = (r["bbox"][1] + r["bbox"][3]) / 2
        s.append(text(X(cx), Y(cy) + 5, r["label"], size=15, fill="#222", anchor="middle"))

    # supports (clamped) — 3 short hatch strokes below the node
    for n in m["nodes"]:
        if n.get("support") == "clamped":
            bx, by = X(n["x"]), Y(n["y"])
            for dx in (-7, 0, 7):
                s.append(f'<line x1="{bx+dx:.1f}" y1="{by+4:.1f}" x2="{bx+dx-6:.1f}" '
                         f'y2="{by+13:.1f}" stroke="#222" stroke-width="1.3"/>')

    for mk in m.get("marks", []):                    # open circles drawn in the scan
        s.append(f'<circle cx="{X(mk["at"][0]):.1f}" cy="{Y(mk["at"][1]):.1f}" r="4" '
                 f'fill="none" stroke="#888"/>')

    # dimension lines: a line between two end ticks, label beside its middle
    for d in m.get("dimensions", []):
        (x0, y0), (x1, y1) = d["from"], d["to"]
        s.append(f'<line x1="{X(x0):.1f}" y1="{Y(y0):.1f}" x2="{X(x1):.1f}" y2="{Y(y1):.1f}" '
                 f'stroke="#444" stroke-width="1.2"/>')
        vert = x0 == x1
        for (tx, ty) in ((x0, y0), (x1, y1)):
            if vert:
                s.append(f'<line x1="{X(tx)-8:.1f}" y1="{Y(ty):.1f}" x2="{X(tx)+8:.1f}" '
                         f'y2="{Y(ty):.1f}" stroke="#444" stroke-width="1.2"/>')
            else:
                s.append(f'<line x1="{X(tx):.1f}" y1="{Y(ty)-8:.1f}" x2="{X(tx):.1f}" '
                         f'y2="{Y(ty)+8:.1f}" stroke="#444" stroke-width="1.2"/>')
        mx, my = X((x0 + x1) / 2), Y((y0 + y1) / 2)
        if vert:
            s.append(text(mx + 14, my + 5, d["label"], fill="#222"))
        else:
            s.append(text(mx, my - 9, d["label"], fill="#222", anchor="middle"))

    if m.get("axes"):                                # small x/y triad, as drawn in the scan
        ax, ay = X(m["axes"]["at"][0]), Y(m["axes"]["at"][1])
        hx, vy = m["axes"]["arms"][0] * scale, m["axes"]["arms"][1] * scale
        s.append(f'<polyline points="{ax:.1f},{ay-vy:.1f} {ax:.1f},{ay:.1f} {ax+hx:.1f},{ay:.1f}" '
                 f'fill="none" stroke="#222" stroke-width="1.4"/>')
        s.append(text(ax, ay - vy - 6, "y", fill="#222", anchor="middle"))
        s.append(text(ax + hx + 10, ay + 5, "x", fill="#222", anchor="middle"))

    # nodes (filled) + labels pushed radially outward from the element centre
    for n in m["nodes"]:
        nx, ny = X(n["x"]), Y(n["y"])
        s.append(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="5" fill="#111"/>')
        if n.get("label"):
            dx, dy = nx - X(ccx), ny - Y(ccy)
            L = math.hypot(dx, dy) or 1
            s.append(text(nx + dx / L * 18, ny + dy / L * 18 + 5, n["label"],
                          fill="#000", anchor="middle"))

    for a in m.get("annotations", []):
        s.append(text(X(a["at"][0]), Y(a["at"][1]) + 5, a["text"], fill="#222", anchor="middle"))

    s.append(text(44, H - 12, m.get("type_code") or m["id"], fill="#000"))
    s.append('</svg>')
    return "\n".join(s)


def render_preview(m, scale=64, margin=44, text_boxes=None):
    """A raster preview from the SAME model — viewable in any Markdown renderer.
    (The .svg is the deliverable; this just guarantees a visible thumbnail.)

    text_boxes: if a list, each label's rough pixel box (x0, y0, x1, y1) is appended. Glyph
    shapes differ from one machine's fonts to the next, so tools/measure.py skips these boxes
    when it compares a regenerated preview with the committed one."""
    from PIL import Image, ImageDraw, ImageFont
    W, H, X, Y, ccx, ccy, math = _bounds(m, scale, margin)
    W, H = int(W), int(H)
    try:
        font = ImageFont.truetype("arial.ttf", 16)
        fbig = ImageFont.truetype("arial.ttf", 17)
    except Exception:
        font = fbig = ImageFont.load_default()
    img = Image.new("RGB", (W, H), "white"); dr = ImageDraw.Draw(img)

    def halo(xy, content, fill, anchor="la", f=None):  # white outline for legibility
        f = f or font; x, y = xy
        if text_boxes is not None:  # generous: covers any font's glyphs and the 2 px halo
            w = 14 * len(str(content)) + 8
            x0 = x - w / 2 if anchor[0] == "m" else x
            y0 = y - 15 if anchor[1] == "m" else y
            text_boxes.append((x0 - 4, y0 - 4, x0 + w + 4, y0 + 34))
        for ox in range(-2, 3):
            for oy in range(-2, 3):
                dr.text((x + ox, y + oy), content, fill="white", anchor=anchor, font=f)
        dr.text((x, y), content, fill=fill, anchor=anchor, font=f)

    def dline(p0, p1, fill, width, dashed=False):  # PIL has no native dashes
        if not dashed:
            dr.line([p0, p1], fill=fill, width=width); return
        (x0, y0), (x1, y1) = p0, p1; L = math.hypot(x1 - x0, y1 - y0) or 1
        ux, uy = (x1 - x0) / L, (y1 - y0) / L; d = 0.0; on = True
        while d < L:
            step = 7 if on else 5; nd = min(d + step, L)
            if on: dr.line([(x0 + ux * d, y0 + uy * d), (x0 + ux * nd, y0 + uy * nd)], fill=fill, width=width)
            d = nd; on = not on

    out = [(X(x), Y(y)) for x, y in m["outline"]]; dr.line(out + [out[0]], fill=(34, 34, 34), width=3)
    for ln in m.get("mesh_lines", []):
        (x0, y0), (x1, y1) = ln["from"], ln["to"]
        dline((X(x0), Y(y0)), (X(x1), Y(y1)), (68, 68, 68), 2, dashed=ln.get("style") == "dashed")
        if ln.get("label"): halo((X(x1) + 30, Y(y1)), ln["label"], (34, 34, 34), anchor="lm")
    for r in m.get("regions", []):
        if not r.get("label"): continue
        cx = (r["bbox"][0] + r["bbox"][2]) / 2; cy = (r["bbox"][1] + r["bbox"][3]) / 2
        halo((X(cx), Y(cy)), r["label"], (34, 34, 34), anchor="mm", f=fbig)
    for n in m["nodes"]:
        if n.get("support") == "clamped":
            bx, by = X(n["x"]), Y(n["y"])
            for dx in (-7, 0, 7): dr.line([(bx + dx, by + 4), (bx + dx - 6, by + 13)], fill=(34, 34, 34), width=2)
    for mk in m.get("marks", []):
        cx, cy = X(mk["at"][0]), Y(mk["at"][1]); dr.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], outline=(136, 136, 136))
    for d in m.get("dimensions", []):
        (x0, y0), (x1, y1) = d["from"], d["to"]; vert = x0 == x1
        dr.line([(X(x0), Y(y0)), (X(x1), Y(y1))], fill=(68, 68, 68), width=2)
        for (tx, ty) in ((x0, y0), (x1, y1)):
            if vert: dr.line([(X(tx) - 8, Y(ty)), (X(tx) + 8, Y(ty))], fill=(68, 68, 68), width=2)
            else: dr.line([(X(tx), Y(ty) - 8), (X(tx), Y(ty) + 8)], fill=(68, 68, 68), width=2)
        mx, my = X((x0 + x1) / 2), Y((y0 + y1) / 2)
        if vert: halo((mx + 14, my), d["label"], (34, 34, 34), anchor="lm")
        else: halo((mx, my - 14), d["label"], (34, 34, 34), anchor="mm")
    if m.get("axes"):
        ax, ay = X(m["axes"]["at"][0]), Y(m["axes"]["at"][1])
        hx, vy = m["axes"]["arms"][0] * scale, m["axes"]["arms"][1] * scale
        dr.line([(ax, ay - vy), (ax, ay), (ax + hx, ay)], fill=(34, 34, 34), width=2)
        halo((ax, ay - vy - 10), "y", (34, 34, 34), anchor="mm"); halo((ax + hx + 10, ay), "x", (34, 34, 34), anchor="mm")
    for n in m["nodes"]:
        nx, ny = X(n["x"]), Y(n["y"])
        dr.ellipse([nx - 5, ny - 5, nx + 5, ny + 5], fill=(17, 17, 17))
        if n.get("label"):
            dx, dy = nx - X(ccx), ny - Y(ccy); L = math.hypot(dx, dy) or 1
            halo((nx + dx / L * 18, ny + dy / L * 18), n["label"], (0, 0, 0), anchor="mm")
    for a in m.get("annotations", []): halo((X(a["at"][0]), Y(a["at"][1])), a["text"], (34, 34, 34), anchor="mm")
    halo((44, H - 22), m.get("type_code") or m["id"], (0, 0, 0))
    return img


def json_text(m):
    """The exact text of a model's JSON file (no trailing newline)."""
    return json.dumps(m, indent=2)


def write(m):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, m["id"] + ".json"), "w", newline="\n", encoding="utf-8") as f:
        f.write(json_text(m))
    with open(os.path.join(OUT, m["id"] + ".svg"), "w", newline="\n", encoding="utf-8") as f:
        f.write(render_svg(m))
    render_preview(m).save(os.path.join(OUT, m["id"] + ".preview.png"))
    print("wrote", m["id"] + ".json + .svg + .preview.png")


# ----------------------------------------------------------------------------
# Geometry below is MEASURED from the scan rendered at 300 DPI (PyMuPDF), not estimated.
# Line positions are the centres of the dark rows; node positions are dot centroids.
# 1 unit = the distance between the outermost bottom-edge node centroids divided by the
# number of gaps between them. Heights run from the centre of the bottom edge. Each value
# is then rounded to the nearest 0.05. The sketches are hand-drawn, so these are the
# proportions the scan shows, not exact design dimensions.
# ----------------------------------------------------------------------------

# ----------------------------------------------------------------------------
# Model 1 — TABLE 4.4, element type (100,101/2)
# Scan (printed p. 97): box 209 x 421 px; band line 286 px above the base; side nodes
# 151 px above the base; an open circle at about (0.65, 1.35).
# ----------------------------------------------------------------------------
elem1 = {
    "id": "elem-100-101-2",
    "kind": "panel_super_element",
    "type_code": "(100,101/2)",
    "source": {"figure": "TABLE 4.4", "page_printed": 97, "row_group": 1},
    "coordinate_system": {"x": "right", "y": "up", "units": "relative"},
    "outline": [[0, 0], [2, 0], [2, 4.05], [0, 4.05]],
    "regions": [
        {"mesh": "refined", "bbox": [0, 2.75, 2, 4.05]},
        {"mesh": "coarse", "bbox": [0, 0, 2, 2.75]},
    ],
    "mesh_lines": [
        {"from": [0, 2.75], "to": [2, 2.75]},
        {"from": [1, 2.75], "to": [1, 4.05]},
    ],
    "nodes": [
        {"id": 1, "x": 0, "y": 0, "support": "clamped"},
        {"id": 2, "x": 1, "y": 0, "support": "clamped"},
        {"id": 3, "x": 2, "y": 0, "support": "clamped"},
        {"id": 4, "x": 0, "y": 1.45},
        {"id": 5, "x": 2, "y": 1.45},
        {"id": 6, "x": 0, "y": 2.75},
        {"id": 7, "x": 2, "y": 2.75},
        {"id": 8, "x": 0, "y": 4.05},
        {"id": 9, "x": 1, "y": 4.05},
        {"id": 10, "x": 2, "y": 4.05},
    ],
    "marks": [{"shape": "open_circle", "at": [0.65, 1.35],
               "meaning": "unknown: drawn in the scan, not explained on this page"}],
    "supports": [{"type": "clamped", "edge": "bottom", "symbol": "hatch"}],
    "semantics_note": ("Type code transcribed verbatim from the scan, (100,101/2), with no space. "
                       "The scan draws no node numbers; the ids here are our own. There is no node "
                       "where the inner vertical line meets the band line. Geometry measured from "
                       "figures/table-4-4.png at 300 DPI."),
    "verified": True,
}

# ----------------------------------------------------------------------------
# Model 2 — TABLE 4.4, element type (3,100,110,110/1,2,2)
# Scan: unit 52.1 px; top edge 417.5 px above the base; band lines 273.8 and 344.1 px;
# inner verticals at the quarter points; side nodes 137.7 px above the base; a node on the
# left end of the lower band line only.
# ----------------------------------------------------------------------------
elem2 = {
    "id": "elem-3-100-110-110-1-2-2",
    "kind": "panel_super_element",
    "type_code": "(3,100,110,110/1,2,2)",
    "source": {"figure": "TABLE 4.4", "page_printed": 97, "row_group": 2},
    "coordinate_system": {"x": "right", "y": "up", "units": "relative"},
    "outline": [[0, 0], [4, 0], [4, 8.0], [0, 8.0]],
    "regions": [
        {"mesh": "refined-4x2", "bbox": [0, 5.25, 4, 8.0]},
        {"mesh": "coarse", "bbox": [0, 0, 4, 5.25]},
    ],
    "mesh_lines": [
        {"from": [0, 5.25], "to": [4, 5.25]},
        {"from": [0, 6.6], "to": [4, 6.6]},
        {"from": [1, 5.25], "to": [1, 8.0]},
        {"from": [2, 5.25], "to": [2, 8.0]},
        {"from": [3, 5.25], "to": [3, 8.0]},
    ],
    "nodes": [
        {"id": 1, "x": 0, "y": 0, "support": "clamped"},
        {"id": 2, "x": 1, "y": 0, "support": "clamped"},
        {"id": 3, "x": 2, "y": 0, "support": "clamped"},
        {"id": 4, "x": 3, "y": 0, "support": "clamped"},
        {"id": 5, "x": 4, "y": 0, "support": "clamped"},
        {"id": 6, "x": 0, "y": 2.65},
        {"id": 7, "x": 4, "y": 2.65},
        {"id": 8, "x": 0, "y": 5.25},
        {"id": 9, "x": 0, "y": 8.0},
        {"id": 10, "x": 2, "y": 8.0},
        {"id": 11, "x": 4, "y": 8.0},
    ],
    "supports": [{"type": "clamped", "edge": "bottom", "symbol": "hatch"}],
    "semantics_note": ("Type code transcribed verbatim; the scan wraps it over two lines as "
                       "(3,100,110, / 110/1,2,2). Graded mesh: a refined 4x2 band at the top, a "
                       "coarse body below. The scan draws no node numbers; the ids here are our "
                       "own. Geometry measured from figures/table-4-4.png at 300 DPI."),
    "verified": True,
}

# ----------------------------------------------------------------------------
# Model 3 — FIG. 3.4(b), assembled coupled super element (numbered nodes)
# Scan (printed p. 68): unit 72.4 px; top edge 370.3 px above the base; dashed lines at
# 296.8 and 223.2 px. The axis sign's corner sits 438.4 px right of node 1 and 3.3 px below
# the base; its arms are 72.6 px (x) and 76.5 px (y) long.
# ----------------------------------------------------------------------------
fig34 = {
    "id": "fig-3-4-b",
    "kind": "coupled_super_element",
    "type_code": None,
    "title": "FIG. 3.4(b) — coupling in level three (Example 1), level-three element",
    "source": {"figure": "FIG. 3.4", "page_printed": 68, "part": "b"},
    "coordinate_system": {"x": "right", "y": "up", "units": "relative"},
    "outline": [[0, 0], [4, 0], [4, 5.1], [0, 5.1]],
    "regions": [
        {"label": "(2)", "bbox": [0, 4.1, 4, 5.1]},
        {"label": "(100)", "bbox": [0, 3.1, 4, 4.1]},
        {"label": "(210)", "bbox": [0, 0, 4, 3.1]},
    ],
    "mesh_lines": [
        {"from": [0, 4.1], "to": [4, 4.1], "style": "dashed", "label": "NCOPL(1)=1"},
        {"from": [0, 3.1], "to": [4, 3.1], "style": "dashed", "label": "NCOPL(2)=2"},
    ],
    "nodes": [
        {"id": 1, "x": 0, "y": 0, "label": "1"},
        {"id": 2, "x": 1, "y": 0, "label": "2"},
        {"id": 3, "x": 2, "y": 0, "label": "3"},
        {"id": 4, "x": 3, "y": 0, "label": "4"},
        {"id": 5, "x": 4, "y": 0, "label": "5"},
        {"id": 6, "x": 4, "y": 3.1, "label": "6"},
        {"id": 7, "x": 4, "y": 5.1, "label": "7"},
        {"id": 8, "x": 0, "y": 5.1, "label": "8"},
        {"id": 9, "x": 0, "y": 3.1, "label": "9"},
    ],
    "axes": {"at": [6.05, -0.05], "arms": [1.0, 1.05]},
    "coupling": [
        {"name": "NCOPL(1)", "value": 1, "interface": "between (2) and (100)"},
        {"name": "NCOPL(2)", "value": 2, "interface": "between (100) and (210)"},
    ],
    "semantics_note": ("Node numbering, sub-element regions (2)/(100)/(210), and coupling "
                       "values NCOPL transcribed from FIG 3.4(b). The B1/B1/B2 band-height "
                       "markers in the scan belong to part (a), not (b), so they are excluded "
                       "here. Geometry measured from figures/fig-3-4.png at 300 DPI."),
    "verified": True,
}

# ----------------------------------------------------------------------------
# Models 4-6 — FIG. 3.4(a), the three element-type primitives (stacked in the scan)
# Scan: width XL = 290.5 px; (2) and (100) are 73.5 px tall (B1); (210) is 222 px tall with
# its dashed line 113.5 px below the top. The B2 dimension runs from the top edge to that
# dashed line, so B2 is the upper sub-band, not the whole height of (210).
# The scan draws the XL dimension once, above (2); each primitive here repeats it.
# ----------------------------------------------------------------------------
def _row(y, xs, support=None):
    return [{"id": 0, "x": x, "y": y, **({"support": support} if support else {})} for x in xs]


def _xl(h):
    return {"label": "XL", "from": [0, h + 0.45], "to": [4, h + 0.45]}


type2 = {
    "id": "fig-3-4-a-type-2",
    "kind": "element_type_primitive",
    "type_code": "(2)",
    "source": {"figure": "FIG. 3.4", "page_printed": 68, "part": "a"},
    "band_height": "B1", "width_symbol": "XL",
    "coordinate_system": {"x": "right", "y": "up", "units": "relative"},
    "outline": [[0, 0], [4, 0], [4, 1.0], [0, 1.0]],
    "nodes": _row(1.0, [0, 4]) + _row(0, [0, 1, 2, 3, 4]),
    "dimensions": [_xl(1.0), {"label": "B1", "from": [4.5, 0], "to": [4.5, 1.0]}],
    "semantics_note": ("Element-type primitive (2): 2 top nodes, 5 bottom nodes, height B1. "
                       "Geometry measured from figures/fig-3-4.png at 300 DPI."),
    "verified": True,
}
type100 = {
    "id": "fig-3-4-a-type-100",
    "kind": "element_type_primitive",
    "type_code": "(100)",
    "source": {"figure": "FIG. 3.4", "page_printed": 68, "part": "a"},
    "band_height": "B1", "width_symbol": "XL",
    "coordinate_system": {"x": "right", "y": "up", "units": "relative"},
    "outline": [[0, 0], [4, 0], [4, 1.0], [0, 1.0]],
    "nodes": _row(1.0, [0, 1, 2, 3, 4]) + _row(0, [0, 1, 2, 3, 4]),
    "dimensions": [_xl(1.0), {"label": "B1", "from": [4.5, 0], "to": [4.5, 1.0]}],
    "semantics_note": ("Element-type primitive (100): 5 top nodes, 5 bottom nodes, height B1. "
                       "Geometry measured from figures/fig-3-4.png at 300 DPI."),
    "verified": True,
}
type210 = {
    "id": "fig-3-4-a-type-210",
    "kind": "element_type_primitive",
    "type_code": "(210)",
    "source": {"figure": "FIG. 3.4", "page_printed": 68, "part": "a"},
    "band_height": "B2", "width_symbol": "XL",
    "coordinate_system": {"x": "right", "y": "up", "units": "relative"},
    "outline": [[0, 0], [4, 0], [4, 3.05], [0, 3.05]],
    "mesh_lines": [{"from": [0, 1.5], "to": [4, 1.5], "style": "dashed"}],
    "nodes": _row(3.05, [0, 1, 2, 3, 4]) + _row(0, [0, 1, 2, 3, 4]),
    "dimensions": [_xl(3.05), {"label": "B2", "from": [4.5, 1.5], "to": [4.5, 3.05]}],
    "semantics_note": ("Element-type primitive (210): 5 top and 5 bottom nodes, an internal "
                       "dashed line near mid-height. The B2 dimension spans the top edge to the "
                       "dashed line only. Geometry measured from figures/fig-3-4.png at 300 DPI."),
    "verified": True,
}

MODELS = (elem1, elem2, fig34, type2, type100, type210)

if __name__ == "__main__":
    for m in MODELS:
        write(m)
    print("done")
