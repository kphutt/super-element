"""
validate_tables.py - phase 3 of the validation system (SE-5): check a numeric table in the
master against RapidOCR's reading of the table's ground-truth crop, cell by cell.

    python tools/validate_tables.py check FILE --table 4.4 --crop table-4-4   # exit 1 on a FAIL
    python tools/validate_tables.py read table-4-4 [--rotate 90]              # RapidOCR reading
    python tools/validate_tables.py crops OUTDIR [FILE] [--plants]            # judge crops
    python tools/validate_tables.py judge-merge RESULTS.json --model M
    python tools/validate_tables.py settle [FILE]                             # judge -> ledger
    python tools/validate_tables.py fixtures                                  # acceptance test
    python tools/validate_tables.py sideways                                  # the rotate test
    python tools/validate_tables.py --self-test                               # needs no scan

The fixture is TABLE 4.4: the hand-checked master in docs/conversion-sample.md against
figures/table-4-4.png, with the files in tests/tables/. `check`, `crops`, `settle` and
`judge-merge` default to it; give FILE, --table, --crop and the file options for another table.
The design is docs/design/thesis-digitization/validation.md, phase 3.

The master table. A caption paragraph starting "TABLE n.n", or "Table n.n" and two
spaces where the scan prints mixed case (italics allowed), then the first
Markdown pipe table after it. Its first row is the header, one cell per printed column, the
words of a spanning heading repeated in each column it spans. A body cell that parses as a
number is a number; the first column holds the row's element label, repeated on every row of
its group, and anything after " — " in it (the links to the models) is ours, not printed.

The reading. RapidOCR on the committed crop, each text segment with its box, committed as JSON
(tests/tables/rapidocr/ for the fixture). The check groups it by position, never by text:
  columns  the x-centres of number-shaped segments, clustered; there must be one cluster per
           numeric column of the master
  rows     number segments clustered by y; a row with two or more cells is a printed row, and
           printed rows pair with master rows in order (their count must agree, `rows`)
  cells    within a row, a segment belongs to the column whose range holds its centre; every
           cell must equal the master's cell exactly, character for character (`cell`); a
           one-cell row (a speck read as a digit) is an extra cell the master must answer for
  header   every segment above the first row and below the caption, given to each column it
           overlaps; per column, its characters top to bottom must equal the master's header
           cell with whitespace and the _ of ε_F removed (`header`)
  caption  the lines from the one starting "TABLE" (or "Table") to the first gap of 1.5
           lines, compared by the characters they print with the master's caption (`caption`)
  labels   the parenthesised labels in the first column, one per row group (`label`)
Three shapes in Chapter V bend these rules (validation.md, "How the table check works"):
first-column labels that print as numbers are left out of the columns and compared one per row;
digits in the header that bridge two columns make the columns be taken again from the last
lines; and where the columns print on alternate half-lines, a one-cell line can be a printed row.

A table with no number column (sketches and type labels, Chapter III) is checked by its words
instead (SE-55): every whitespace-separated word of the master's pipe table, a spanning heading
counted once, must match a word RapidOCR read in the crop below the caption, and the other way
round, compared as multisets by the characters they print (`word`). Where a word sits is not
checked. A reading segment wholly inside one of the crop's SKETCH_REGIONS is left out, so a
speck in a sketch read as a digit does not count. `read --rotate 90` reads a sideways table
turned upright; the reading's boxes are then in the upright frame, and the judge crops turn too.

A disagreement is one FAIL line. The ledger settles it only where the blind judge (phase 2's
prompt, docs/design/thesis-digitization/judge-prompt.md) read the crop of that cell, header,
caption or label exactly as the master has it. `check`, `settle` and the self-test need only
the standard library; `read`, `crops` and `sideways` need the wheels in
tools/requirements-ocr-ab.txt.
"""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("validate_prose", ROOT / "tools" / "validate_prose.py")
vp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vp)

FIGURES = ROOT / "figures"
FIXTURES = ROOT / "tests" / "tables"
JUDGE_PROMPT = vp.JUDGE_PROMPT
FIXTURE = {"file": ROOT / "docs" / "conversion-sample.md", "table": "4.4", "crop": "table-4-4"}
MIN_SCORE = vp.MIN_SCORE
NUMBER = re.compile(r"[-+]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)")
NUMBERISH = re.compile(r"[-+.:,;'\s]*[0-9][0-9.,:;'\s-]*")   # what a printed number reads as
COLUMN_GAP = 90         # x-centres further apart than this (3 characters) are two columns
CONTEXT = 4             # characters of context each side of a caption disagreement
CROP_PAD = 12           # judge crop padding, px
CROP_ZOOM = 2
SPAN_SHARE = 0.25       # a header segment belongs to a column it overlaps by this share
PAIR_SHARE = 0.5        # a misread word is offered to the judge as the master word this alike
TURNS = (0, 90, 180, 270)  # `read --rotate`: degrees clockwise that turn the crop upright
STRIP_PAD = 60          # `read --cuts`: white px round each strip, so a cell at its edge reads

# Where the sketches sit in a table's crop, in the reading's pixels (after any
# --rotate): crop name -> [(left, top, right, bottom)]. A reading segment wholly inside one is a
# mark in a drawing, not a word of the table (the way the prose check leaves out a crop).
SKETCH_REGIONS = {
    "table-3-1": [(0, 276, 1860, 2278)],                       # the growth-pattern sketches
    "table-3-2": [(700, 275, 1300, 1850)],                     # the element sketches
    "table-3-3": [(0, 330, 700, 1210), (0, 1280, 700, 2150)],  # the element sketches
    "table-3-5": [(270, 550, 520, 1770)],                      # the storage bar's side labels
    "table-4-2": [(1453, 248, 1783, 2031)],                    # the node-numbering key
}


class Fail(dict):
    """One mismatch."""


def glyphs(text):
    """The characters a cell or caption prints: LaTeX Greek letters as their glyphs, then
    whitespace, $, braces and the script marks _ and ^ removed, NFKC, the minus sign folded."""
    text = re.sub(r"\\(?:var)?epsilon(?![A-Za-z])", "ε", text)
    text = re.sub(r"\\[A-Za-z]+", "", text)
    # Only the minus sign is folded onto the hyphen: the typewriter prints one mark for both.
    # Dashes are not folded, so an en or em dash where the scan has a hyphen stays a
    # difference (plant C1, SE-1 issue 15).
    text = unicodedata.normalize("NFKC", text).replace("−", "-")
    return "".join(c for c in text if not c.isspace() and c not in "${}_^*")


def label_glyphs(text):
    """glyphs() of a row label, where a * is a printed footnote mark, not Markdown emphasis."""
    return glyphs(unicodedata.normalize("NFKC", text).replace("*", "∗"))


# ----------------------------------------------------------------------------
# The master table
# ----------------------------------------------------------------------------
CAPTION = vp.TABLE_CAPTION  # one definition, so the prose check leaves out what this checks


def find_table(text, number):
    """{caption, header, rows, start, end} for TABLE <number>, or None. number is a table key
    (validate_prose.table_key): `4.6 (continued)` finds the continued part."""
    for m in CAPTION.finditer(text):
        if vp.table_key(m) != number:
            continue
        lines = text[m.end():].split("\n")
        rows, off, started = [], m.end(), False
        start = end = None
        for line in lines:
            off_line = off
            off += len(line) + 1
            if line.lstrip().startswith("|"):
                if not started:
                    start, started = off_line, True
                rows.append(line)
                end = off_line + len(line)
            elif started:
                break
            elif CAPTION.match(line):
                break
        if not rows:
            return None
        cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
        body = [r for r in cells[1:] if not all(re.fullmatch(r":?-{3,}:?", c) for c in r)]
        return {"caption": m.group(1).strip(), "header": cells[0], "rows": body,
                "start": m.start(), "end": end}
    return None


def label_of(cell):
    cell = cell.split(" — ")[0]
    cell = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", cell)
    return cell.replace("`", "").strip()


def numeric_columns(rows):
    """The number columns: every body cell a number or blank, and at least one a number. TABLE
    3.4 prints no ND = 2 numbers in rows 13 to 18; a column of sketches alone stays a word one."""
    return [c for c in range(len(rows[0])) if any(r[c] for r in rows)
            and all(not r[c] or NUMBER.fullmatch(r[c]) for r in rows)]


# ----------------------------------------------------------------------------
# The reading: segments grouped by position
# ----------------------------------------------------------------------------
def _mid(box, axis):
    return (box[axis] + box[axis + 2]) / 2


def lines_of(segs, height):
    """Segments grouped into lines by their y-centre, each line sorted by x."""
    out = []
    for s in sorted(segs, key=lambda s: _mid(s["box"], 1)):
        if out and _mid(s["box"], 1) - _mid(out[-1][-1]["box"], 1) <= height / 2:
            out[-1].append(s)
        else:
            out.append([s])
    return [sorted(line, key=lambda s: s["box"][0]) for line in out]


def staggered(rows, ncols):
    """True when the number columns print on alternate half-lines, as TABLE 5.4 sets each
    multiple between two exponents: no row fills two number columns side by side."""
    return len(ncols) > 1 and not any(r[a] and r[b] for r in rows
                                      for a, b in zip(ncols, ncols[1:]))


def number_labels(rows, ncols):
    """True when the first column is a label that prints as a number, one to a row: TABLE 5.1's
    10^7, TABLE 5.2's `1 (1)*`, TABLE 5.6's 10-11. TABLE 4.6's `2x(102)` stands for four rows."""
    labels = [label_of(r[0]) for r in rows]
    return 0 not in ncols and len(set(labels)) == len(rows) \
        and all(re.match("[0-9]", lab) for lab in labels)


def structure(reading, master):
    """Group a reading into caption, header, columns, rows and labels. Returns (parts, fails)."""
    fails = []
    # A mark in a sketch is not part of a number table either: TABLE 4.2's node-numbering key
    # sits in its own bordered column, right of the last number column.
    regions = SKETCH_REGIONS.get(reading["crop"], [])
    segs = [s for s in reading["segments"]
            if not any(vp._inside(s["box"], (None, *r)) for r in regions)]  # guard: sketch-number
    h = sorted(s["box"][3] - s["box"][1] for s in segs)[len(segs) // 2] if segs else 50
    ncols = numeric_columns(master["rows"]) if master["rows"] else []
    # Caption: from the line holding "TABLE" (or "Table") down to the first gap of 1.5 lines.
    lines = lines_of(segs, h)
    cap_lines = []
    for k, line in enumerate(lines):
        if any(s["text"].startswith(("TABLE", "Table")) for s in line):
            cap_lines = [line]
            for nxt in lines[k + 1:]:
                if _mid(nxt[0]["box"], 1) - _mid(cap_lines[-1][0]["box"], 1) > 1.5 * h:
                    break
                cap_lines.append(nxt)
            break
    cap_ids = {id(s) for line in cap_lines for s in line}
    cap_bottom = max((s["box"][3] for s in cap_ids_segs(cap_lines)), default=0)
    # Columns: x-centres of number-shaped segments below the caption.
    nums = [s for s in segs if id(s) not in cap_ids and s["box"][1] > cap_bottom
            and NUMBERISH.fullmatch(s["text"])]
    # A printed column has a number in most of the rows it fills; a few specks in a row of the
    # sketch column do not make one. So a cluster needs numbers in at least half the rows of the
    # master's sparsest number column: TABLE 4.2 prints each mode number once per six rows.
    filled = min((sum(1 for r in master["rows"] if r[c]) for c in ncols), default=0)
    min_size = max(1, (filled + 1) // 2)  # guard: sparse-column

    def column_centres(nums):
        clusters = []
        for x in sorted(_mid(s["box"], 0) for s in nums):
            if clusters and x - clusters[-1][-1] <= COLUMN_GAP:
                clusters[-1].append(x)
            else:
                clusters.append([x])
        out = [sum(c) / len(c) for c in clusters if len(c) >= min_size]
        # Labels that print as numbers cluster too, left of the number columns.
        return out[1:] if numbers_left and len(out) == len(ncols) + 1 else out  # guard: left
    numbers_left = number_labels(master["rows"], ncols)
    centres = column_centres(nums)
    top = cap_bottom
    if len(centres) != len(ncols):
        # Digits in the header can bridge two columns (TABLE 5.3's `n = 7` stands between CASE 1
        # and CASE 2). Then the body is the last lines, as many as the master has rows.
        last = [line for line in lines_of(nums, h) if len(line) >= 2][-len(master["rows"]):]
        top = min((s["box"][1] for line in last for s in line), default=0) - 1
        centres = column_centres([s for s in nums if s["box"][1] > top])  # guard: header-digits
    if not ncols:  # no number column: the table is checked by its words (SE-55)
        return {"caption": cap_lines, "cap_bottom": cap_bottom, "words": True}, fails
    if len(centres) != len(ncols):  # guard: columns
        fails.append(Fail(part="columns", where="-",
                          detail=f"{len(centres)} number columns in the reading, "
                                 f"{len(ncols)} in the master"))
        return None, fails
    bounds = [(centres[k - 1] + centres[k]) / 2 for k in range(1, len(centres))]
    first_left = centres[0] - (centres[1] - centres[0]) / 2 if len(centres) > 1 \
        else centres[0] - 3 * COLUMN_GAP
    col_ranges = []
    for k in range(len(centres)):
        lo = first_left if k == 0 else bounds[k - 1]
        hi = bounds[k] if k < len(bounds) else reading["size"][0]
        col_ranges.append((lo, hi))

    def col_of(s):
        x = _mid(s["box"], 0)
        for k, (lo, hi) in enumerate(col_ranges):
            if lo <= x < hi:
                return k
        return None
    # Rows: segments inside the number columns, clustered by y.
    body = [s for s in segs if id(s) not in cap_ids and s["box"][1] > top
            and col_of(s) is not None]
    # A column printed once per group of rows does not group the rows: TABLE 4.2 prints
    # each mode number once, centred between the third and fourth rows of its group, where it
    # would chain the two into one line. Rows are grouped by the other number columns; each
    # value of a sparse column then joins the last row starting above it (a quarter line of
    # slack), or is a line of its own above the first.
    nums_body = [s for s in body if NUMBERISH.fullmatch(s["text"])]
    # Only a column filled in under half the rows counts (TABLE 3.4's shorter columns are still
    # printed row by row, so they group rows like any other).
    rows = master["rows"]
    sparse = {k for k, c in enumerate(ncols) if 2 * sum(1 for r in rows if r[c]) < len(rows)}
    halves = staggered(rows, ncols)
    if halves:
        sparse = set()  # every column is about half blank there, and all of them group rows
    grid_rows = lines_of([s for s in nums_body if col_of(s) not in sparse], h)
    for s in sorted((s for s in nums_body if col_of(s) in sparse), key=lambda s: s["box"][1]):
        above = [r for r in grid_rows if min(t["box"][1] for t in r) <= s["box"][1] + h / 4]
        if above:  # guard: sparse-row
            above[-1].append(s)
        else:
            grid_rows.insert(0, [s])
    # A printed row has two cells; where the master numbers its rows (TABLE 3.4), one of them is
    # the row's number, so digits in the header ("ND = 2") and specks above it are not a row.
    numbered = ncols[0] == 0 and all(r[0] for r in master["rows"])  # guard: numbered-all
    printed = [r for r in grid_rows if len(r) >= 2
               and (not numbered or any(col_of(s) == 0 for s in r))]  # guard: numbered-row
    if halves and printed:
        # A half-line may hold one number (TABLE 5.4's last two). So every line from the first
        # with two counts, but for one-cell lines past the master's last row, which stay strays.
        printed = grid_rows[grid_rows.index(printed[0]):]
        while len(printed) > len(rows) and len(printed[-1]) == 1:  # guard: half-stray
            printed.pop()
    body_top = min((s["box"][1] for r in printed for s in r), default=reading["size"][1])
    # Rows wholly above the first printed row are the header's, which the header check
    # compares; a row that reaches into the body stays, so a mark there is still a stray.
    grid_rows = [r for r in grid_rows
                 if not numbered or max(s["box"][3] for s in r) >= body_top]  # guard: header-rows
    # Header: everything between the caption and the first printed row, with a segment that
    # starts above the body's top and reaches into the row, which the body leaves out.
    head = [s for s in segs if id(s) not in cap_ids and s["box"][1] > cap_bottom
            and (s["box"][3] < body_top or s["box"][1] <= top)]  # guard: straddle
    label_left = col_ranges[0][0]
    head_cols = {}
    for s in head:
        x0, x1 = s["box"][0], s["box"][2]
        ranges = [(0, label_left)] + col_ranges
        for k, (lo, hi) in enumerate(ranges):
            ov = min(x1, hi) - max(x0, lo)
            if ov > SPAN_SHARE * min(x1 - x0, hi - lo):
                head_cols.setdefault(k, []).append(s)
    # Labels: parenthesised text left of the number columns, below the header.
    labels, cur = [], None
    if numbers_left and printed:  # one label a row, beside it (`10`, a raised `5` apart), with
        # every segment the header and the number columns leave out, however high the first row's
        # exponent stands or far right a label reaches
        labels = [[] for _ in printed]
        for s in (s for s in segs if _mid(s["box"], 0) < label_left  # guard: wide-label
                  and body_top <= s["box"][3]):  # guard: first-exponent
            min(zip(printed, labels), key=lambda row: abs(
                _mid(_box(row[0]), 1) - _mid(s["box"], 1)))[1].append(s)
        labels = [sorted(lab, key=lambda s: s["box"][0]) for lab in labels]
    for s in sorted((s for s in segs if not numbers_left  # guard: label-rows
                     and s["box"][2] <= label_left and s["box"][1] >= body_top
                     and re.search(r"[()/]", s["text"])), key=lambda s: _mid(s["box"], 1)):
        if cur is None or s["text"].lstrip().startswith("("):
            cur = [s]
            labels.append(cur)
        else:
            cur.append(s)
        if s["text"].rstrip().endswith(")"):
            cur = None
    return {"caption": cap_lines, "cols": col_ranges, "col_of": col_of, "rows": grid_rows,
            "printed": printed, "head": head_cols, "labels": labels, "body_top": body_top,
            "cap_bottom": cap_bottom, "label_left": label_left, "line_h": h}, fails


def cap_ids_segs(cap_lines):
    return [s for line in cap_lines for s in line]


def _text(segs, h):
    return " / ".join(" ".join(s["text"] for s in line) for line in lines_of(segs, h))


def _box(segs):
    return [min(s["box"][0] for s in segs), min(s["box"][1] for s in segs),
            max(s["box"][2] for s in segs), max(s["box"][3] for s in segs)]


def words(text):
    """The words a text prints: split on whitespace, each by its glyphs."""
    return [g for g in map(glyphs, text.split()) if g]


def master_words(master):
    """The words of a master pipe table: the header, the words a cell opens with that also
    open the cell left of it (a spanning heading, whole or over sub-headings) counted once,
    then every body cell. An image link prints nothing, a link prints its text, and " — " and
    after is ours, as in the first column (label_of)."""
    def cell(c):
        return words(label_of(re.sub(r"!\[[^\]]*\]\([^)]*\)", "", c)))
    out, left = [], []
    for ws in map(cell, master["header"]):
        n = 0
        while n < min(len(ws), len(left)) and ws[n] == left[n]:
            n += 1
        out += ws[n:]
        left = ws
    return out + [w for r in master["rows"] for c in r for w in cell(c)]


def word_items(master, reading, parts, add):
    """Add one item per reading segment holding a word the master lacks, and one per master
    word the reading lacks that no such segment answers for (`word`).

    The segment's item offers the judge the segment as the master would print it: each extra
    word swapped for the master word most like it (PAIR_SHARE or more alike), else dropped."""
    regions = SKETCH_REGIONS.get(reading["crop"], [])
    segs = [s for s in reading["segments"] if s["box"][1] > parts["cap_bottom"]
            and not any(vp._inside(s["box"], (None, *r)) for r in regions)]
    want = Counter(master_words(master))
    got = Counter(w for s in segs for w in words(s["text"]))
    missing, extra = want - got, got - want
    for s in sorted(segs, key=lambda s: (s["box"][1], s["box"][0])):
        ws, mine = words(s["text"]), []
        for w in ws:
            if extra[w] <= 0:
                mine.append(w)
                continue
            extra[w] -= 1
            best = max((m for m in missing if missing[m] > 0), default=None,
                       key=lambda m: SequenceMatcher(None, w, m, autojunk=False).ratio())
            if best and SequenceMatcher(None, w, best, autojunk=False).ratio() >= PAIR_SHARE:
                missing[best] -= 1
                mine.append(best)
        if mine != ws:  # guard: word
            add("word", f"at ({s['box'][0]}, {s['box'][1]})", " ".join(mine), " ".join(ws),
                [s["box"]])
    for w in sorted(w for w in missing if missing[w] > 0):  # guard: word-missing
        add("word", "not read", " ".join([w] * missing[w]), "", [])


# ----------------------------------------------------------------------------
# The check
# ----------------------------------------------------------------------------
LEDGER_KEYS = {"table", "part", "where", "master", "reading", "scan", "by", "evidence", "reason"}


def ledger_fails(ledger):
    fails = []
    for n, e in enumerate(ledger.get("settled", [])):
        if set(e) != LEDGER_KEYS or e.get("scan") != "master":  # guard: ledger-invalid
            fails.append(Fail(part="ledger", where="-",
                              detail=f"settled entry {n} is malformed or does not side with the "
                                     "master (fix the master instead)"))
        elif not isinstance(e["by"], str) or e["by"] not in vp.SETTLERS:  # guard: ledger-by
            fails.append(Fail(part="ledger", where="-",
                              detail=f"settled entry {n} is by {e['by']!r}, not one of "
                                     f"{', '.join(sorted(vp.SETTLERS))}"))
    if set(ledger) - {"about", "settled"}:
        fails.append(Fail(part="ledger", where="-", detail="unknown top-level keys"))
    return fails


def check_table(text, number, reading, ledger, judge=None):
    """Check TABLE <number> in a master text against a reading. Returns {fails, items, notes}.

    Each item is one comparison: part, where, master and reading values, the crop pieces the
    judge reads, and whether it agrees. judge: the judge file's data, for vp.unread().
    """
    fails = ledger_fails(ledger)
    notes, items = [], []
    master = find_table(text, number)
    if master is None:  # guard: no-table
        return {"fails": fails + [Fail(part="table", where="-",
                                       detail=f"no TABLE {number} caption and pipe table")],
                "items": [], "notes": []}
    if reading is None:  # guard: no-reading
        return {"fails": fails + [Fail(part="reading", where="-",
                                       detail="no RapidOCR reading of the crop")],
                "items": [], "notes": []}
    parts, f = structure(reading, master)
    fails += f
    if parts is None:
        return {"fails": fails, "items": [], "notes": []}

    def add(part, where, m, r, pieces, whole=None):
        """whole: (master, reading) for the whole crop the judge reads, when the item is
        only a window of it (a caption disagreement)."""
        items.append({"part": part, "where": where, "master": m, "reading": r,
                      "pieces": [list(map(int, p)) for p in pieces], "agree": m == r,
                      "whole": list(whole or (m, r))})
    # Caption.
    cap = cap_ids_segs(parts["caption"])
    mg, rg = glyphs(master["caption"]), glyphs(" ".join(s["text"] for s in cap))
    if mg != rg:
        ops = [op for op in SequenceMatcher(None, mg, rg, autojunk=False).get_opcodes()
               if op[0] != "equal"]
        for _, a1, a2, b1, b2 in ops:  # guard: caption
            add("caption", f"at {mg[max(0, a1 - CONTEXT):a1]!r}",
                mg[max(0, a1 - CONTEXT):a2 + CONTEXT], rg[max(0, b1 - CONTEXT):b2 + CONTEXT],
                [_box(cap)] if cap else [], whole=(mg, rg))
    else:
        add("caption", "-", mg, rg, [_box(cap)] if cap else [])
    if parts.get("words"):
        word_items(master, reading, parts, add)
        return settle(number, reading, ledger, items, fails, notes, judge)
    h = parts["line_h"]
    ncols = numeric_columns(master["rows"])
    names = master["header"]
    # Header, column by column.
    for k, name in enumerate(names):
        col = 0 if k not in ncols else ncols.index(k) + 1
        segs = parts["head"].get(col, [])
        rtext = "".join(glyphs(s["text"]) for line in lines_of(segs, h) for s in line)
        # The judge's crop: each heading that spans past this column, as its own piece, then
        # the column's own band of the header, below the spanning headings.
        lo, hi = parts["cols"][col - 1] if col > 0 else (0, parts["label_left"])
        spanning = [s for s in segs if s["box"][0] < lo - CROP_PAD or s["box"][2] > hi + CROP_PAD]
        top = max([s["box"][3] for s in spanning], default=parts["cap_bottom"])
        pieces = [s["box"] for s in sorted(spanning, key=lambda s: s["box"][1])]
        pieces.append([lo, top, hi, parts["body_top"] - CROP_PAD])
        add("header", f"column {k + 1}", glyphs(name), rtext, pieces)  # guard: header
    # Rows and cells.
    printed = parts["printed"]
    if len(printed) != len(master["rows"]):  # guard: rows
        fails.append(Fail(part="rows", where="-",
                          detail=f"{len(printed)} printed rows in the reading, "
                                 f"{len(master['rows'])} in the master"))
    else:
        k = -1
        for row in parts["rows"]:
            if row in printed:
                k = printed.index(row)
                mrow = master["rows"][k]
                y0 = min(s["box"][1] for s in row)
                y1 = max(s["box"][3] for s in row)
                for c, mc in enumerate(ncols):
                    segs = [s for s in row if parts["col_of"](s) == c]
                    lo, hi = parts["cols"][c]
                    add("cell", f"row {k + 1}, column {mc + 1}", mrow[mc],  # guard: cell
                        " ".join(s["text"] for s in segs).strip(), [[lo, y0, hi, y1]])
            else:
                for s in row:  # a stray one-cell row: the master has nothing there
                    c = parts["col_of"](s)
                    lo, hi = parts["cols"][c]
                    add("cell", f"after row {k + 1}, column {ncols[c] + 1}", "",  # guard: stray
                        s["text"], [[lo, s["box"][1], hi, s["box"][3]]])
    # Labels: one per group of rows, unless the first column is itself a number column (TABLE
    # 3.4 numbers its rows), whose cells the cell check has compared.
    groups = []
    for r in (master["rows"] if 0 not in ncols else []):
        lab = label_of(r[0])
        if not groups or groups[-1] != lab:
            groups.append(lab)
    got = [("".join(s["text"] for s in lab), [_box(lab)] if lab else [])
           for lab in parts["labels"]]
    for k in range(max(len(groups), len(got))):
        m = groups[k] if k < len(groups) else ""
        r, pieces = got[k] if k < len(got) else ("", [])
        m, r = label_glyphs(m), label_glyphs(r)  # guard: label-mark
        add("label", f"group {k + 1}", m, r, pieces)  # guard: label
    return settle(number, reading, ledger, items, fails, notes, judge)


def settle(number, reading, ledger, items, fails, notes, judge):
    """Settle the items against the ledger: {fails, items, notes}."""
    pins = {(e["table"], e["part"], e["where"], e["master"], e["reading"]): e
            for e in ledger.get("settled", []) if set(e) == LEDGER_KEYS}
    used = set()
    for it in items:
        it["crop"] = crop_id(reading, it["pieces"]) if it["pieces"] else None
        if it["agree"]:
            continue
        pin = (number, it["part"], it["where"], it["master"], it["reading"])
        if pin in pins:  # guard: settled
            used.add(pin)
            it["settled"] = pins[pin]
            why = vp.unread(pins[pin], it["crop"], judge)
            if why:
                fails.append(Fail(part="ledger", where=it["where"],
                                  detail=f"{it['part']} {it['where']}: {why}"))
            continue
        fails.append(Fail(part=it["part"], where=it["where"], master=it["master"],
                          reading=it["reading"], item=it))
    for e in ledger.get("settled", []):
        if set(e) == LEDGER_KEYS and e["table"] == number and (  # guard: other-table
                e["table"], e["part"], e["where"], e["master"], e["reading"]) not in used:
            notes.append(f"stale ledger entry {e['part']} {e['where']}: matches no disagreement")
    return {"fails": fails, "items": items, "notes": notes}


def format_fail(label, number, f):
    if "master" in f:
        return (f"FAIL {label} TABLE {number} [{f['part']} {f['where']}] master "
                f"\"{f['master']}\" vs second reading \"{f['reading']}\"")
    return f"FAIL {label} TABLE {number} [{f['part']}] {f['detail']}"


def report(label, number, res, verbose=False):
    for f in res["fails"]:
        print(format_fail(label, number, f))
    for n in res["notes"]:
        print(f"NOTE {n}")
    if verbose:
        for it in res["items"]:
            state = "agrees" if it["agree"] else ("settled" if "settled" in it else "open")
            print(f"ok   [{it['part']} {it['where']}] {it['master']!r}: {state}")
    print(f"{label} TABLE {number}: {len(res['items'])} comparisons, "
          f"{sum(1 for i in res['items'] if 'settled' in i)} settled in the ledger, "
          f"{len(res['fails'])} FAIL")
    return 1 if res["fails"] else 0  # guard: exit


# ----------------------------------------------------------------------------
# read, crops, judge
# ----------------------------------------------------------------------------
def crop_id(reading, pieces):
    parts = [reading["crop"], CROP_PAD, CROP_ZOOM, pieces]
    if reading.get("rotate"):  # guard: crop-id-rotate (an unturned crop keeps its old id)
        parts.append(reading["rotate"])
    key = json.dumps(parts)
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def upright(img, turn):
    """The image turned `turn` degrees clockwise (PIL's rotate turns counter-clockwise)."""
    return img.rotate(-turn, expand=True) if turn else img


def strips(size, cuts):
    """The regions `read` reads one at a time, (left, top, right, bottom): the whole crop, or
    with cuts (top, [x, ...]) the whole width above top, then below it the strips between the
    xs. RapidOCR runs the narrow columns of TABLE 4.1 together into one segment
    ("34.0|34.0|34.062.0"); read apart at the ruled lines between them, each reads alone."""
    w, h = size
    if not cuts:
        return [(0, 0, w, h)]
    top, xs = cuts
    edges = [0, *sorted(xs), w]
    return [(0, 0, w, top)] + [(a, top, b, h) for a, b in zip(edges, edges[1:])]


def shift(box, region):
    """A box read in a padded strip (STRIP_PAD of white round it), in the crop's frame."""
    dx, dy = region[0] - STRIP_PAD, region[1] - STRIP_PAD
    return [box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy]


def read_png(png, crop, turn=0, cuts=None):
    """RapidOCR's reading of a crop, turned upright first: {crop, size, rotate, engine,
    segments, dropped}, the boxes and size in the upright frame. cuts: see strips()."""
    from importlib.metadata import version
    from PIL import Image, ImageOps
    from rapidocr import RapidOCR
    img = upright(Image.open(png), turn)
    engine = RapidOCR(params={"Global.use_cls": False, "Global.log_level": "error"})
    segs, dropped = [], []
    for region in strips(img.size, cuts):
        part = img.crop(region) if cuts else img
        res = engine(ImageOps.expand(part, border=STRIP_PAD, fill="white") if cuts else part)
        found = res.boxes is not None and len(res.boxes)
        for quad, text, score in zip(*((res.boxes, res.txts, res.scores) if found else ((),) * 3)):
            box = vp._box(quad)
            seg = {"text": text.strip(), "score": round(float(score), 4),
                   "box": shift(box, region) if cuts else box}
            (segs if score >= MIN_SCORE and seg["text"] else dropped).append(seg)
    segs.sort(key=lambda s: (s["box"][1], s["box"][0]))
    out = {"crop": crop, "size": list(img.size), "rotate": turn,
           "engine": f"rapidocr {version('rapidocr')}, onnxruntime {version('onnxruntime')}, "
                     f"use_cls off, min_score {MIN_SCORE}",
           "segments": segs, "dropped": dropped}
    if cuts:
        out["cuts"] = [cuts[0], sorted(cuts[1])]
    return out


def parse_cuts(text):
    """`--cuts 700:1340,1483,1617` -> (700, [1340, 1483, 1617])."""
    top, xs = text.split(":")
    return int(top), [int(x) for x in xs.split(",")]


def cmd_read(args):
    out = read_png(FIGURES / f"{args.crop}.png", args.crop, args.rotate,
                   parse_cuts(args.cuts) if args.cuts else None)
    dest = Path(args.readings) if args.readings else FIXTURES / "rapidocr"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / f"{args.crop}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n",
                                           encoding="utf-8", newline="\n")
    print(f"{args.crop}: {len(out['segments'])} segments, {len(out['dropped'])} dropped")
    return 0


def render_crop(item, png, reading):
    from PIL import Image
    page = upright(Image.open(png), reading.get("rotate", 0)).convert("L")
    parts = []
    for x0, y0, x1, y1 in item["pieces"]:
        box = (max(0, x0 - CROP_PAD), max(0, y0 - CROP_PAD), min(page.width, x1 + CROP_PAD),
               min(page.height, y1 + CROP_PAD))
        p = page.crop(box)
        parts.append(p.resize((p.width * CROP_ZOOM, p.height * CROP_ZOOM), Image.LANCZOS))
    gap = 24
    out = Image.new("L", (max(p.width for p in parts),
                          sum(p.height for p in parts) + gap * (len(parts) - 1)), 255)
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height + gap
    return out


def shown(path):
    """A path as printed: relative to the repo inside it, as given outside it."""
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def resolve(args):
    path = Path(args.file).resolve() if getattr(args, "file", None) else FIXTURE["file"]
    number = getattr(args, "table", None) or FIXTURE["table"]
    crop = getattr(args, "crop", None) or FIXTURE["crop"]
    rdir = Path(args.readings) if getattr(args, "readings", None) else FIXTURES / "rapidocr"
    ledger = Path(args.ledger) if getattr(args, "ledger", None) else FIXTURES / "ledger.json"
    judge = Path(args.judge) if getattr(args, "judge", None) else FIXTURES / "judge.json"
    rpath = rdir / f"{crop}.json"
    reading = json.loads(rpath.read_text(encoding="utf-8")) if rpath.exists() else None
    return shown(path), path.read_text(encoding="utf-8"), number, crop, reading, ledger, judge


def load_json(path, empty):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else empty


def cmd_crops(args):
    label, text, number, crop, reading, lpath, jpath = resolve(args)
    masters = [text]
    if args.plants:
        masters += [t for _, t in apply_plants(text, number)]
    judge = load_json(jpath, {"readings": {}})
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    seen = {}
    for m in masters:
        for it in check_table(m, number, reading, {"settled": []})["items"]:
            if it["agree"] or not it["crop"] or it["crop"] in seen:
                continue
            if args.all or it["crop"] not in judge["readings"]:
                seen[it["crop"]] = it
    for cid, it in seen.items():
        render_crop(it, FIGURES / f"{crop}.png", reading).save(out / f"{cid}.png")
    print(f"wrote {len(seen)} crops to {out}")
    return 0


def cmd_judge_merge(args):
    *_, jpath = resolve(args)
    judge = load_json(jpath, {"prompt": JUDGE_PROMPT.relative_to(ROOT).as_posix(),
                              "readings": {}})
    new = json.loads(Path(args.results).read_text(encoding="utf-8"))
    sha = hashlib.sha256(JUDGE_PROMPT.read_bytes()).hexdigest()
    for cid, lines in new.items():
        judge["readings"][cid] = {"lines": [lines] if isinstance(lines, str) else lines,
                                  "model": args.model, "prompt_sha256": sha}
    judge["readings"] = dict(sorted(judge["readings"].items()))
    jpath.parent.mkdir(parents=True, exist_ok=True)
    jpath.write_text(json.dumps(judge, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                     newline="\n")
    print(f"{len(new)} judge readings merged into {shown(jpath)}")
    return 0


def verdict(item, judge):
    r = judge.get("readings", {}).get(item["crop"]) if item.get("crop") else None
    if r is None:
        return None, None
    norm = label_glyphs if item["part"] == "label" else glyphs  # guard: judge-mark
    got = norm("".join(r["lines"]))
    master, reading = item.get("whole", (item["master"], item["reading"]))
    if got == glyphs(master):  # guard: judge-master
        return "master", r["lines"]
    if got == glyphs(reading):
        return "reading", r["lines"]
    return "split", r["lines"]


def cmd_settle(args):
    label, text, number, crop, reading, lpath, jpath = resolve(args)
    ledger = load_json(lpath, {"settled": []})
    if ledger_fails(ledger):
        print("the ledger is malformed; fix it first")
        return 1
    judge = load_json(jpath, {"readings": {}})
    res = check_table(text, number, reading, ledger)
    added, person = 0, []
    for f in res["fails"]:
        it = f.get("item")
        if it is None:
            person.append((f, None, None))
            continue
        v, lines = verdict(it, judge)
        if v == "master":
            ledger["settled"].append({
                "table": number, "part": it["part"], "where": it["where"],
                "master": it["master"], "reading": it["reading"], "scan": "master",
                "by": "blind judge", "evidence": f"crop {it['crop']} read {' / '.join(lines)!r}",
                "reason": "the judge read the crop exactly as the master has it"})
            added += 1
        else:
            person.append((f, v, lines))
    lpath.parent.mkdir(parents=True, exist_ok=True)
    lpath.write_text(json.dumps(ledger, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                     newline="\n")
    print(f"{added} disagreements settled by the blind judge and written to the ledger")
    for f, v, lines in person:
        why = {"reading": "the judge sides with the second reading",
               "split": "the judge agrees with neither", None: "no judge reading"}[v]
        print(f"PERSON {format_fail(label, number, f)}: {why}"
              + (f", judge read {' / '.join(lines)!r}" if lines else ""))
    print(f"{len(person)} for a person")
    return 1 if person else 0


# ----------------------------------------------------------------------------
# fixtures: the acceptance test on TABLE 4.4
# ----------------------------------------------------------------------------
def apply_plants(text, number):
    plants = json.loads((FIXTURES / "plants.json").read_text(encoding="utf-8"))["plants"]
    t = find_table(text, number)
    a, b = t["start"], t["end"]
    out = []
    for p in plants:
        block = text[a:b]
        if block.count(p["find"]) != p.get("count", 1):
            sys.exit(f"error: plant {p['id']}: {p['find']!r} is not {p.get('count', 1)} times "
                     f"in TABLE {number}")
        out.append((p, text[:a] + block.replace(p["find"], p["replace"]) + text[b:]))
    return out


def cmd_check(args):
    label, text, number, _, reading, lpath, jpath = resolve(args)
    res = check_table(text, number, reading, load_json(lpath, {"settled": []}),
                      load_json(jpath, {"readings": {}}))
    return report(label, number, res, args.verbose)


def cmd_fixtures(args):
    label, text, number, crop, reading, lpath, jpath = resolve(args)
    ledger = load_json(lpath, {"settled": []})
    judge = load_json(jpath, {"readings": {}})
    status = 0
    print(f"## The verified fixture: TABLE {number}")
    clean = check_table(text, number, reading, ledger, judge)
    if report(label, number, clean) or clean["notes"]:
        status = 1
    raw = check_table(text, number, reading, {"settled": []})
    tally = {}
    print("\n## RapidOCR's disagreements with the master, and the judge")
    print("| Part | Where | Master | RapidOCR | Judge read | Verdict |")
    print("|---|---|---|---|---|---|")
    for it in raw["items"]:
        tally.setdefault(it["part"], [0, 0, 0])
        tally[it["part"]][0] += 1
        if it["agree"]:
            continue
        tally[it["part"]][1] += 1
        v, lines = verdict(it, judge)
        tally[it["part"]][2] += v == "master"
        if v != "master":
            status = 1
        print(f"| {it['part']} | {it['where']} | `{it['master']}` | `{it['reading']}` | "
              f"{' / '.join(lines) if lines else '(none)'} | {v or 'no judge reading'} |")
    print("\n| Part | Compared | RapidOCR disagreed | Judge read as the master |")
    print("|---|---|---|---|")
    for part, (n, d, j) in tally.items():
        print(f"| {part} | {n} | {d} | {j} |")
    print("\n## Planted errors")
    print("| Plant | What was planted | Flagged | FAIL line | Judge read | Verdict |")
    print("|---|---|---|---|---|---|")
    for plant, planted in apply_plants(text, number):
        res = check_table(planted, number, reading, ledger, judge)
        base = {format_fail(label, number, f) for f in clean["fails"]}
        new = [f for f in res["fails"] if format_fail(label, number, f) not in base]
        line, read, vs = "-", "-", "-"
        if new:
            line = format_fail(label, number, new[0])
            asked = [f for f in new if "item" in f]
            verdicts = [verdict(f["item"], judge) for f in asked]
            if any(v in ("master", None) for v, _ in verdicts):
                status = 1
            read = " ; ".join(" / ".join(lines) if lines else "(none)" for _, lines in verdicts)
            vs = ", ".join(sorted({{"master": "CONFIRMED the planted error",
                                    "reading": "sides with the scan", "split": "split",
                                    None: "no judge reading"}[v] for v, _ in verdicts})) \
                or "not asked"
        else:
            status = 1
        print(f"| {plant['id']} | {plant['note']} | {len(new) if new else 'NO'} | `{line}` | "
              f"{read} | {vs} |")
    print("\nfixtures " + ("passed" if status == 0 else "FAILED"))
    return status


SIDEWAYS = ("*TABLE 9.1  SIDEWAYS PLANT*\n\n| TYPE | REMARKS |\n|---|---|\n"
            "| (100) | start element |\n| (200) | end element last step |\n")


def cmd_sideways(args):
    """The rotate option on a planted sideways table, TABLE 9.1 drawn here and printed turned a
    quarter counter-clockwise, as TABLE 3.5 is. Read with --rotate 90 it must pass the word
    check, read as it lies it must fail, and a judge crop of one word, turned the same way,
    must read as that word. Needs the OCR wheels, not the scan."""
    import contextlib
    import io
    import tempfile
    from PIL import Image, ImageDraw, ImageFont
    global FIGURES
    font = ImageFont.load_default(size=44)
    img = Image.new("L", (1500, 760), 255)
    draw = ImageDraw.Draw(img)
    draw.text((60, 40), "TABLE 9.1  SIDEWAYS PLANT", font=font, fill=0)
    for k, (a, b) in enumerate((("TYPE", "REMARKS"), ("(100)", "start element"),
                                ("(200)", "end element last step"))):
        draw.line((40, 170 + 170 * k, 1460, 170 + 170 * k), fill=0, width=4)
        draw.text((80, 220 + 170 * k), a, font=font, fill=0)
        draw.text((520, 220 + 170 * k), b, font=font, fill=0)
    status, figures = 0, FIGURES
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "sideways.png"
        img.rotate(90, expand=True).save(png)
        for turn, want in ((90, 0), (0, 1)):
            FIGURES = Path(tmp)  # `read` as run from the command line, on the planted crop
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    cmd_read(parser().parse_args(["read", "sideways", "--rotate", str(turn),
                                                  "--readings", tmp]))
            finally:
                FIGURES = figures
            reading = json.loads((Path(tmp) / "sideways.json").read_text(encoding="utf-8"))
            res = check_table(SIDEWAYS, "9.1", reading, {"settled": []})
            size = [img.width, img.height] if turn % 180 else [img.height, img.width]  # upright
            got = 1 if res["fails"] or reading["size"] != size else 0
            print(f"read --rotate {turn}: {len(res['fails'])} FAIL "
                  f"({'as it should' if got == want else 'WRONG'})")
            status |= got != want
        reading = read_png(png, "sideways", 90)
        seg = next((s for s in reading["segments"] if s["text"] == "REMARKS"), None)
        if seg is None:
            print("no segment REMARKS in the upright reading")
            return 1
        render_crop({"pieces": [seg["box"]]}, png, reading).save(Path(tmp) / "judge.png")
        got = [s["text"] for s in read_png(Path(tmp) / "judge.png", "judge")["segments"]]
        print(f"judge crop of REMARKS reads {got}")
        status |= got != ["REMARKS"]
    print("sideways " + ("passed" if status == 0 else "FAILED"))
    return status


# ----------------------------------------------------------------------------
# Self-test
# ----------------------------------------------------------------------------
def self_check():
    """Each fail-closed case must trip its own guard. Deleting a `# guard:` line, or making
    its condition never true, makes a case here fail."""
    import contextlib
    import io

    def must(cond, what):
        if not cond:
            sys.exit(f"self-check: {what}")
    master = ("*TABLE 1.1  SMALL TABLE*\n\n"
              "| Type | Mode | Mass ε_F | Mass ε_S |\n|---|---|---|---|\n"
              "| (1,2) — [data](x.json) | 1 | 0.10 | -2.8 |\n"
              "| (1,2) | 2 | 35.0 | 0.018 |\n"
              "| (3/4) | 1 | 7.5 | 0.239 |\n")

    def seg(text, x0, y0, x1, y1):
        return {"text": text, "score": 1.0, "box": [x0, y0, x1, y1]}
    segs = [seg("TABLE 1.1 SMALL TABLE", 100, 50, 700, 100),
            seg("Type", 100, 300, 220, 350), seg("Mode", 400, 300, 520, 350),
            seg("Mass", 650, 250, 1050, 300), seg("εF", 650, 320, 750, 370),
            seg("εS", 950, 320, 1050, 370)]
    rows = [("1", "0.10", "-2.8", 500), ("2", "35.0", "0.018", 600), ("1", "7.5", "0.239", 700)]
    for mode, a, b, y in rows:
        segs += [seg(mode, 440, y, 480, y + 50), seg(a, 650, y, 760, y + 50),
                 seg(b, 940, y, 1060, y + 50)]
    segs += [seg("(1,2)", 100, 800, 250, 850), seg("(3/4)", 100, 900, 250, 950)]
    reading = {"crop": "synthetic", "size": [1200, 1000], "segments": segs, "dropped": []}
    empty = {"settled": []}
    clean = check_table(master, "1.1", reading, empty)
    must(not clean["fails"], f"the clean synthetic table failed: {clean['fails']}")
    must(find_table(master, "1.1")["rows"][0][0].startswith("(1,2)"), "find_table is wrong")
    # A caption typed in mixed case, as Chapter V's `Table 5.3  FORCES ...` is, reads the same.
    mixed = check_table(master.replace("*TABLE 1.1", "*Table 1.1"), "1.1",
                        {**reading, "segments": [{**segs[0], "text": "Table 1.1 SMALL TABLE"}]
                         + segs[1:]}, empty)
    must(not mixed["fails"], f"case 'caption-mixed-case': {mixed['fails']}")
    # A table continued on another page: `4.6 (continued)` finds the continued part only.
    split = ("TABLE 4.6  FREQUENCIES\n\n| a |\n|---|\n| 1 |\n\n"
             "TABLE 4.6 (continued)\n\n| a |\n|---|\n| 2 |\n")
    must(find_table(split, "4.6")["rows"] == [["1"]]
         and find_table(split, "4.6 (continued)")["rows"] == [["2"]]
         and find_table(split, "4.6 (continued)")["caption"] == "TABLE 4.6 (continued)",
         "find_table does not tell a continued part from the first")

    def sub(old, new, text=master, count=1):
        must(text.count(old) == count, f"bad case text {old!r}")
        return text.replace(old, new)

    def with_segs(edit):
        return {**reading, "segments": edit([dict(s) for s in segs])}
    cases = [  # (case, part, master, reading, ledger)
        ("cell", "cell", sub("0.239", "0.229"), reading, empty),
        ("cell-moved", "cell", sub("| 35.0 | 0.018 |", "| 0.018 | 35.0 |"), reading, empty),
        ("cell-sign", "cell", sub("-2.8", "2.8"), reading, empty),
        ("header", "header", sub("Mass ε_S", "Masses ε_S"), reading, empty),
        ("caption", "caption", sub("SMALL TABLE*", "SMALL TABLES*"), reading, empty),
        ("label", "label", sub("| (3/4) |", "| (3/5) |"), reading, empty),
        ("rows", "rows", master + "| (3/4) | 2 | 8.1 | 0.006 |\n", reading, empty),
        ("columns", "columns", master, with_segs(lambda s: [x for x in s
                                                            if x["text"] not in ("0.10", "35.0", "7.5")]), empty),
        ("stray", "cell", master, with_segs(lambda s: s + [seg("0", 950, 800, 970, 830)]), empty),
        ("no-table", "table", sub("TABLE 1.1", "TABLE 1.2"), reading, empty),
        ("no-reading", "reading", master, None, empty),
        ("ledger-invalid", "ledger", master, reading, {"settled": [{"table": "1.1"}]}),
    ]
    for case, part, text, rd, led in cases:
        try:
            found = check_table(text, "1.1", rd, led)["fails"]
        except Exception as err:  # a missing guard can also show up as a crash
            sys.exit(f"self-check: case '{case}' crashed instead of failing cleanly: {err!r}")
        must(part in {f["part"] for f in found},
             f"case '{case}' was accepted (failures: {[(f['part'], f.get('detail')) for f in found]})")
    # settled: a pinned entry settles exactly its disagreement; a change reopens it.
    broken = sub("0.239", "0.229")
    it = next(f["item"] for f in check_table(broken, "1.1", reading, empty)["fails"])
    entry = {"table": "1.1", "part": it["part"], "where": it["where"], "master": it["master"],
             "reading": it["reading"], "scan": "master", "by": "agent", "evidence": "t", "reason": "t"}
    # ledger-by: the three settlers the prose check knows, and no other value (SE-38).
    for by in ("blind judge", "person", "agent"):
        must(not ledger_fails({"settled": [{**entry, "by": by}]}),
             f"case 'ledger-by': an entry by {by!r} was refused")
    for by in ("x", ["agent"], None):
        found = ledger_fails({"settled": [{**entry, "by": by}]})
        want = f"settled entry 0 is by {by!r}, not one of agent, blind judge, person"
        must([(f["part"], f["where"], f["detail"]) for f in found] == [("ledger", "-", want)],
             f"case 'ledger-by': an entry by {by!r} gave {found}")
    must(not check_table(broken, "1.1", reading, {"settled": [entry]})["fails"],
         "case 'settled' did not settle its entry")
    must(check_table(sub("0.229", "0.219", broken), "1.1", reading, {"settled": [entry]})["fails"],
         "case 'settled': a changed cell stayed settled")
    # judge-first: an agent's entry whose crop the judge never read fails (SE-65).
    for judge, want in (({"readings": {it["crop"]: {"lines": ["x"]}}}, []),
                        ({"readings": {}}, [{
                            "part": "ledger", "where": it["where"],
                            "detail": f"{it['part']} {it['where']}: "
                                      f"{vp.unread(entry, it['crop'], {'readings': {}})}"}])):
        got = check_table(broken, "1.1", reading, {"settled": [entry]}, judge)["fails"]
        must([dict(f) for f in got] == want, f"case 'judge-first' gave {got}")
    # judge-master: the judge settles only on an exact match with the master.
    for lines, want in ((["0.229"], "master"), (["0.239"], "reading"), (["0.2?9"], "split")):
        got, _ = verdict(it, {"readings": {it["crop"]: {"lines": lines}}})
        must(got == want, f"case 'judge-master' read {lines} as {got}, not {want}")
    # judge-mark: a label's footnote mark counts for the judge too, on either side; in a cell a
    # * is emphasis. A full-width one is the same mark.
    for part, m, r, line, want in (("label", "1(1)", "1(1)∗", "1 (1)*", "reading"),
                                   ("label", "1(1)∗", "1(1)", "1 (1)＊", "master"),
                                   ("label", "1(1)∗", "1(1)", "1 (1)", "reading"),
                                   ("cell", "0.2", "0.3", "*0.2*", "master")):
        got, _ = verdict({"part": part, "master": m, "reading": r, "crop": "c"},
                         {"readings": {"c": {"lines": [line]}}})
        must(got == want, f"case 'judge-mark' read {line} in a {part} as {got}, not {want}")
    # exit
    for res, want in ((check_table(broken, "1.1", reading, empty), 1), (clean, 0)):
        with contextlib.redirect_stdout(io.StringIO()):
            code = report("t", "1.1", res)
        must(code == want, f"case 'exit' exited {code}, not {want}")
    # blank: a number column may leave a cell blank; a column with no number is not one.
    must(numeric_columns([["1", "", "x", ""], ["2", "5", "", ""]]) == [0, 1],
         "case 'blank' found the wrong number columns")
    # numbered-rows: a first column of row numbers is a number column, with no label check.
    numbered = ("TABLE 1.2  NUMBERED ROWS\n\n| No. | A | B |\n|---|---|---|\n"
                "| 1 | 11 | |\n| 2 | 12 | -7 |\n")
    nsegs = [seg("TABLE 1.2 NUMBERED ROWS", 100, 50, 700, 100), seg("No.", 100, 300, 200, 350),
             seg("A", 430, 300, 470, 350), seg("B", 730, 300, 770, 350)]
    for no, a, b, y in (("1", "11", "", 500), ("2", "12", "-7", 600)):
        nsegs += [seg(no, 130, y, 170, y + 50), seg(a, 420, y, 480, y + 50)]
        nsegs += [seg(b, 720, y, 780, y + 50)] if b else []
    nread = {"crop": "synthetic-numbered", "size": [1000, 800], "segments": nsegs, "dropped": []}
    got = check_table(numbered, "1.2", nread, empty)["fails"]
    must(not got, f"case 'numbered-rows' failed: {[(f['part'], f.get('where')) for f in got]}")
    # numbered-row, header-rows: a row of digits over the headings (TABLE 3.4's "ND = 2" and
    # "ND = 3") is neither a printed row nor cells; the header check still reads the digits.
    hsegs = nsegs + [seg("2", 435, 230, 465, 270), seg("3", 735, 230, 765, 270)]
    hnum = numbered.replace("| No. | A | B |", "| No. | 2 A | 3 B |")
    got = check_table(hnum, "1.2", {**nread, "segments": hsegs}, empty)["fails"]
    must(not got, f"case 'numbered-row'/'header-rows' failed: "
                  f"{[(f['part'], f.get('where')) for f in got]}")
    # straddle: a stray that starts above the first printed row and runs into it, or ends
    # just where it starts, is a cell disagreement, not dropped between header and body.
    for bottom in (510, 500):
        strad = {**nread, "segments": nsegs + [seg("9", 735, 430, 765, bottom)]}
        got = check_table(numbered, "1.2", strad, empty)["fails"]
        must(any(f.get("reading") == "9" for f in got),
             f"case 'straddle' dropped a stray ending at y {bottom}: "
             f"{[(f['part'], f.get('where')) for f in got]}")
    # header-rows-unnumbered: in a table that does not number its rows, a one-cell row wholly
    # above the first printed row is still a stray cell, even when the header prints its digit.
    unum = sub("| Type | Mode | Mass ε_F | Mass ε_S |", "| Type | Mode | Mass ε_F 9 | Mass ε_S |")
    got = check_table(unum, "1.1", with_segs(lambda ss: ss + [seg("9", 690, 400, 720, 440)]),
                      empty)["fails"]
    must(any(f.get("reading") == "9" and f["part"] == "cell" for f in got),
         f"case 'header-rows-unnumbered' dropped the stray: "
         f"{[(f['part'], f.get('where')) for f in got]}")
    # sparse: TABLE 4.2's shape. The mode number is printed once per group of three rows,
    # between its first two; a key of node numbers in a sketch sits right of the numbers.
    sparse = ("TABLE 1.3  SPARSE MODES\n\n| Mode | Node | A |\n|---|---|---|\n"
              "| 1 | 1 | 0.5 |\n| | 2 | 0.7 |\n| | 3 | 0.8 |\n"
              "| 2 | 1 | 0.9 |\n| | 2 | 1.1 |\n| | 3 | 1.2 |\n")
    ssegs = [seg("TABLE 1.3 SPARSE MODES", 100, 50, 700, 100), seg("Mode", 100, 300, 220, 350),
             seg("Node", 400, 300, 520, 350), seg("A", 680, 300, 720, 350)]
    for i, (node, a) in enumerate((("1", "0.5"), ("2", "0.7"), ("3", "0.8"),
                                   ("1", "0.9"), ("2", "1.1"), ("3", "1.2"))):
        ssegs += [seg(node, 440, 500 + 100 * i, 480, 550 + 100 * i),
                  seg(a, 650, 500 + 100 * i, 750, 550 + 100 * i)]
    ssegs += [seg("1", 140, 560, 180, 610), seg("2", 140, 860, 180, 910),  # the mode numbers
              seg("7", 950, 520, 990, 570), seg("9", 950, 700, 990, 750)]  # the sketch's key
    sread = {"crop": "synthetic-sparse", "size": [1200, 1200], "segments": ssegs, "dropped": []}
    SKETCH_REGIONS["synthetic-sparse"] = [(900, 450, 1100, 1100)]
    try:
        # sketch-number, sparse-column, numbered-all, sparse-row: the table reads clean.
        got = check_table(sparse, "1.3", sread, empty)["fails"]
        must(not got, f"case 'sparse' failed: {[(f['part'], f.get('where')) for f in got]}")
        # sparse-row slack: a mode number typed a little above its group's first row joins it.
        high = [seg("1", 140, 490, 180, 540) if s["box"] == [140, 560, 180, 610] else s
                for s in ssegs]
        got = check_table(sparse, "1.3", {**sread, "segments": high}, empty)["fails"]
        must(not got, f"case 'sparse-slack' failed: {[(f['part'], f.get('where')) for f in got]}")
        # sparse-row: a mode number above the first row is a stray cell, not a crash.
        try:
            got = check_table(sparse, "1.3", {**sread, "segments": ssegs + [
                seg("4", 140, 420, 180, 470)]}, empty)["fails"]
        except Exception as err:
            sys.exit(f"self-check: case 'sparse-row' crashed: {err!r}")
        must(any(f.get("reading") == "4" and f["part"] == "cell" for f in got),
             f"case 'sparse-row' dropped the stray: {[(f['part'], f.get('where')) for f in got]}")
    finally:
        del SKETCH_REGIONS["synthetic-sparse"]
    shapes_check(must, seg, empty)
    # cuts: `read --cuts` reads the band above TOP whole and the strips below it apart, and a
    # box read in a padded strip comes back in the crop's frame.
    must(parse_cuts("700:1340,1483") == (700, [1340, 1483]), "case 'cuts': parse_cuts is wrong")
    must(strips((100, 50), None) == [(0, 0, 100, 50)]
         and strips((100, 50), (10, [60, 30])) == [(0, 0, 100, 10), (0, 10, 30, 50),
                                                  (30, 10, 60, 50), (60, 10, 100, 50)],
         f"case 'cuts': strips is wrong: {strips((100, 50), (10, [60, 30]))}")
    must(shift([70, 80, 90, 100], (30, 10, 60, 50)) == [40, 30, 60, 50],
         "case 'cuts': shift is wrong")
    # other-table: an entry for another table in the same ledger is not stale here.
    other = {"table": "9.9", "part": "cell", "where": "row 1, column 1", "master": "1",
             "reading": "2", "scan": "master", "by": "agent", "evidence": "t", "reason": "t"}
    must(not check_table(master, "1.1", reading, {"settled": [other]})["notes"],
         "case 'other-table' called another table's entry stale")
    try:
        SKETCH_REGIONS["synthetic-words"] = [(100, 400, 400, 700)]
        words_check(must, seg, empty)
    finally:
        SKETCH_REGIONS.pop("synthetic-words")
    files_check(must, master, reading, empty, sub)
    # rotate: --rotate N turns the crop N degrees clockwise, PIL's rotate(-N), never for 0.
    class Img:
        def rotate(self, angle, expand=False):
            return ("rotated", angle, expand)
    img = Img()
    must(upright(img, 0) is img and upright(img, 90) == ("rotated", -90, True),
         "case 'rotate' turned the crop the wrong way")
    turns = []
    for turn in ("90", "180", "270", "45"):
        with contextlib.redirect_stderr(io.StringIO()), contextlib.suppress(SystemExit):
            turns.append(parser().parse_args(["read", "c", "--rotate", turn]).rotate)
    must(turns == [90, 180, 270] and parser().parse_args(["read", "c"]).rotate == 0,
         f"case 'rotate' took --rotate as {turns}")


def shapes_check(must, seg, empty):
    """The three shapes of Chapter V's tables: labels that print as numbers, digits in the
    header between two columns, and columns printed on alternate half-lines."""
    def fails(master, segs):
        reading = {"crop": "synthetic-shape", "size": [1200, 1000], "segments": segs,
                   "dropped": []}
        try:
            return [(f["part"], f.get("where"), f.get("master"), f.get("reading"))
                    for f in check_table(master, "1.4", reading, empty)["fails"]]
        except Exception as err:
            sys.exit(f"self-check: a 'shapes' case crashed: {err!r}")

    def table(header, rows):
        return "TABLE 1.4  SHAPES\n\n" + "\n".join(
            "| " + " | ".join(r) + " |" for r in [header, ["---"] * len(header), *rows]) + "\n"
    cap = seg("TABLE 1.4 SHAPES", 100, 50, 700, 100)
    # number-labels: `10` and its raised exponent are two segments beside the row, the first
    # exponent starting above the row's numbers; `2 (3)` has a bracket like an element label.
    master = table(["k", "A", "B"], [["10^7", "1.1", "2.1"], ["2 (3)", "1.2", "2.2"],
                                     ["10^5", "1.3", "2.3"]])
    head = [cap, seg("k", 130, 300, 160, 350), seg("A", 520, 300, 560, 350),
            seg("B", 820, 300, 860, 350)]
    nums = [seg(f"{c}.{i + 1}", x, 500 + 100 * i, x + 80, 550 + 100 * i)
            for i in range(3) for c, x in ((1, 500), (2, 800))]
    labels = [seg("7", 185, 485, 205, 520), seg("10", 120, 500, 180, 550),
              seg("2", 120, 600, 150, 650), seg("(3)", 170, 600, 230, 650),
              seg("10", 120, 700, 180, 750), seg("5", 185, 685, 205, 720)]
    got = fails(master, head + nums + labels)
    must(not got, f"case 'number-labels' failed: {got}")
    got = fails(master.replace("10^5", "10^6"), head + nums + labels)
    must(got == [("label", "group 3", "106", "105")], f"case 'number-labels': 10^6 gave {got}")
    got = fails(master, head + nums + labels[:2] + labels[4:])
    must(got == [("label", "group 2", "2(3)", "")], f"case 'number-labels': a lost one gave {got}")
    star = labels[:3] + [seg("(3)*", 170, 600, 245, 650)] + labels[4:]
    got = fails(master.replace("2 (3)", "2 (3)*"), head + nums + star)
    must(not got, f"case 'number-labels': a footnote mark gave {got}")
    got = fails(master, head + nums + star)
    must(got == [("label", "group 2", "2(3)", "2(3)∗")],
         f"case 'number-labels': a footnote mark the master lost gave {got}")
    got = fails(master.replace("2 (3)", "2 (3)*"), head + nums + labels)
    must(got == [("label", "group 2", "2(3)∗", "2(3)")],
         f"case 'number-labels': a footnote mark the reading lost gave {got}")
    # The first exponent still counts when its middle stands above the row, down to its last pixel.
    for y in (480, 465):
        high = [seg("7", 185, y, 205, y + 35)] + labels[1:]
        got = fails(master, head + nums + high)
        must(not got, f"case 'number-labels': a high exponent gave {got}")
        got = fails(master.replace("10^7", "10"), head + nums + high)
        must(got == [("label", "group 1", "10", "107")],
             f"case 'number-labels': a lost high exponent gave {got}")
    # So does a label piece that reaches into the first number column (which starts at x = 390).
    for x in (330, 340, 359):
        wide = labels[:3] + [seg("(3)", x, 600, x + 60, 650)] + labels[4:]
        got = fails(master, head + nums + wide)
        must(not got, f"case 'number-labels': a wide label at {x} gave {got}")
        got = fails(master.replace("2 (3)", "2"), head + nums + wide)
        must(got == [("label", "group 2", "2", "2(3)")],
             f"case 'number-labels': a lost wide label at {x} gave {got}")
    # A label the reading garbles into letters is no cluster, so no number column is dropped.
    odd = [seg("IO7", 120, 500, 200, 550), seg("2(3)", 120, 600, 230, 650),
           seg("IO5", 120, 700, 200, 750)]
    got = fails(master, head + nums + odd)
    must([g[:2] for g in got] == [("label", "group 1"), ("label", "group 3")],
         f"case 'number-labels': garbled labels gave {got}")
    # Two clusters too many is still a columns failure, not two columns of labels.
    got = fails(master, head + nums + labels + [seg("8", 320, y, 340, y + 50)
                                                for y in (500, 600, 700)])
    must([g[0] for g in got] == ["columns"], f"case 'number-labels': an extra column gave {got}")
    # A cluster beside word labels is a column the master lacks, and is not dropped.
    worded = master.replace("10^7", "one").replace("2 (3)", "two").replace("10^5", "three")
    got = fails(worded, head + nums + labels)
    must([g[0] for g in got] == ["columns"], f"case 'number-labels': word labels gave {got}")
    # A speck between two rows is a stray there, not a row.
    got = fails(master, head + nums + labels + [seg("4", 530, 565, 550, 585)])
    must(got == [("cell", "after row 1, column 2", "", "4")],
         f"case 'number-labels': a speck between rows gave {got}")
    # A reading with no row at all fails on its rows, also with a label at the crop's bottom edge.
    one = table(["k", "A"], [["10^7", "1.1"], ["2 (3)", "1.2"]])
    got = fails(one, head[:3] + [seg("1.1", 500, 500, 580, 550), seg("1.2", 500, 600, 580, 650),
                                 seg("10", 120, 500, 180, 550), seg("2", 120, 950, 150, 1000)])
    must([g[0] for g in got][:1] == ["rows"], f"case 'number-labels': no printed row gave {got}")
    # One label for several rows (TABLE 4.6's `2x(102)`), or words, keep the element-label rule.
    must(number_labels([["1", "5"], ["2", "5"]], [1]) and not number_labels(
        [["2x(1)", "5"], ["2x(1)", "6"]], [1]) and not number_labels(
        [["1", "5"], ["x", "6"]], [1]) and not number_labels([["1", "5"]], [0, 1]),
        "case 'number-labels' took the wrong first columns")
    # header-digits: the 7 stands between two columns 120 pixels apart, over `1` and `2`.
    master = table(["", "Floor", "n = 7 CASE 1", "n = 7 CASE 2"],
                   [["UP", "11", "1.8", "3.5"], ["UP", "10", "2.3", "4.5"],
                    ["UP", "9", "4.3", "8.6"]])
    head = [cap, seg("Floor", 60, 300, 200, 350), seg("n = ", 420, 200, 690, 250),
            seg("7", 545, 200, 575, 250), seg("CASE", 420, 300, 480, 350),
            seg("1", 485, 300, 515, 350), seg("CASE", 560, 300, 602, 350),
            seg("2", 605, 300, 635, 350)]
    body = [seg(v, x, 500 + 100 * i, x + 80, 550 + 100 * i)
            for i, r in enumerate((("11", "1.8", "3.5"), ("10", "2.3", "4.5"), ("9", "4.3", "8.6")))
            for v, x in zip(r, (80, 460, 580))]
    up = ("label", "group 1", "UP", "")  # the words down the side, which the reading lacks
    got = fails(master, head + body)
    must(got == [up], f"case 'header-digits' gave {got}")
    got = fails(master, head + body + [seg("8", 495, 850, 505, 870)])
    must(("cell", "after row 3, column 3", "", "8") in got and len(got) == 2,
         f"case 'header-digits': a speck below the body gave {got}")
    # A number the master lacks is reported wherever it starts, above the first row or in it.
    for y in range(440, 550, 5):
        got = fails(master, head + body + [seg("6.6", 465, y, 535, y + 45)])
        must(len(got) > 1 and any("6.6" in str(g) or g[0] == "rows" for g in got),
             f"case 'header-digits': an extra number at {y} gave {got}")
    got = fails(master, head + body[:3] + body[6:])  # a body row the reading lost
    must(any(g[0] in ("rows", "cell") for g in got), f"case 'header-digits': a lost row gave {got}")
    got = fails(master, [cap, body[1]])
    must([g[0] for g in got] == ["columns"], f"case 'header-digits': one number gave {got}")
    # half-lines: TABLE 5.4's shape, each pair of numbers half a line below the last, the two
    # numbers of a pair 15 pixels apart (the page is tilted), the last rows one number each.
    rows = [["7.00", "", "7.10", ""], ["", "5.62", "", "3.98"], ["6.25", "", "6.40", ""],
            ["", "5.63", "", "3.97"], ["", "", "4.00", ""]]
    master = table(["n", "m", "N", "M"], rows)
    segs = [cap] + [seg(h, x, 300, x + 40, 350) for h, x in
                    (("n", 120), ("m", 420), ("N", 720), ("M", 1020))]
    segs += [seg(v, 100 + 300 * c, 500 + 45 * i + 5 * c, 200 + 300 * c, 550 + 45 * i + 5 * c)
             for i, r in enumerate(rows) for c, v in enumerate(r) if v]
    segs = [{**s, "box": [s["box"][0], s["box"][1] + 5, s["box"][2], s["box"][3] + 5]}
            if s["text"] == "7.10" else s for s in segs]
    got = fails(master, segs)
    must(not got, f"case 'half-lines' failed: {got}")
    moved = table(["n", "m", "N", "M"], [rows[0], ["", "5.62", "", ""], ["6.25", "", "6.40", ""],
                                         ["", "5.63", "", "3.98"], ["", "", "4.00", "3.97"]])
    must(fails(moved, segs), "case 'half-lines': numbers moved down a row were accepted")
    got = fails(master, segs + [seg("6", 450, 800, 470, 830), seg("3", 450, 220, 470, 250)])
    must(("cell", "after row 5, column 2", "", "6") in got
         and ("cell", "after row 0, column 2", "", "3") in got and len(got) == 3,
         f"case 'half-lines': specks above and below the rows gave {got}")
    got = fails(master, segs[:-1])  # the last one-number row is not in the reading
    must([g[0] for g in got] == ["rows"], f"case 'half-lines': a lost last row gave {got}")
    got = fails(master, segs + [seg("9", 130, 760, 160, 800), seg("8", 730, 760, 760, 800)])
    must([g[0] for g in got] == ["rows"], f"case 'half-lines': a row too many gave {got}")
    apart = [cap] + [seg(v, 100 + 300 * c, y, 200 + 300 * c, y + 40) for v, c, y in
                     (("7.00", 0, 400), ("7.10", 2, 460), ("5.62", 1, 520), ("3.98", 3, 580))]
    got = fails(master, apart)  # no line of two numbers at all
    must(got and got[0][0] == "rows", f"case 'half-lines': single numbers gave {got}")
    got = fails(master, segs[:5])
    must([g[0] for g in got] == ["columns"], f"case 'half-lines': an empty body gave {got}")
    must(staggered([["1", "", "2"], ["", "3", ""]], [0, 1, 2])
         and not staggered([["1", "", "2"], ["", "3", "4"]], [0, 1, 2])
         and not staggered([["1"], [""]], [0]), "case 'half-lines': staggered is wrong")


def files_check(must, master, reading, empty, sub):
    """SE-58: `crops`, `settle` and `judge-merge` act on the chapter file and paths given."""
    import contextlib
    import io
    import tempfile
    broken = sub("0.239", "0.229")
    it = next(f["item"] for f in check_table(broken, "1.1", reading, empty)["fails"])

    def run(cmd, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cmd(parser().parse_args(list(argv)))
        return code, out.getvalue()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        chapter, rdir = tmp / "chapter.md", tmp / "readings"
        rdir.mkdir()
        chapter.write_text(broken, encoding="utf-8")
        (rdir / "synthetic.json").write_text(json.dumps(reading), encoding="utf-8")
        opts = ["--table", "1.1", "--crop", "synthetic", "--readings", str(rdir),
                "--ledger", str(tmp / "ledger.json"), "--judge", str(tmp / "judge.json")]
        # crops: the chapter file is read (the fixture has no TABLE 1.1), one crop is cut.
        real, made = globals()["render_crop"], []

        class Stub:
            def save(self, path):
                made.append(Path(path).name)
        globals()["render_crop"] = lambda *_: Stub()
        try:
            code, out = run(cmd_crops, "crops", str(tmp / "out"), str(chapter), *opts)
        finally:
            globals()["render_crop"] = real
        must(code == 0 and made == [f"{it['crop']}.png"],
             f"case 'crops-file' cut {made} from {out!r}")
        # judge-merge: a judge file outside the repo is written and printed as given.
        (tmp / "results.json").write_text(json.dumps({it["crop"]: it["master"]}), encoding="utf-8")
        code, out = run(cmd_judge_merge, "judge-merge", str(tmp / "results.json"),
                        "--model", "m", *opts)
        must(code == 0 and str(tmp / "judge.json") in out
             and list(json.loads((tmp / "judge.json").read_text(encoding="utf-8"))["readings"])
             == [it["crop"]], f"case 'judge-outside' gave {code}, {out!r}")
        parsed = [parser().parse_args(argv).file for argv in
                  (["check", "f"], ["settle", "f"], ["crops", "o", "f"])]
        parsed += [parser().parse_args([c]).file for c in ("check", "settle")]
        must(parsed == ["f", "f", "f", None, None], f"case 'file-argument' parsed {parsed}")
        must(resolve(parser().parse_args(["settle", str(ROOT / "docs" / "conversion-sample.md"),
                                                *opts]))[0]
             == "docs/conversion-sample.md", "case 'shown' printed a repo file with its path")
        # printed paths: inside the repo relative, outside as given (SE-58's second fault).
        must(shown(ROOT / "a" / "b.md") == "a/b.md" and shown(chapter) == str(chapter)
             and resolve(parser().parse_args(["settle", str(chapter), *opts]))[0] == str(chapter),
             "case 'shown' printed a path the wrong way")
        real_root, real_prompt = globals()["ROOT"], globals()["JUDGE_PROMPT"]
        (tmp / "prompt.md").write_text("p", encoding="utf-8")
        globals().update(ROOT=tmp, JUDGE_PROMPT=tmp / "prompt.md")
        try:
            code, out = run(cmd_judge_merge, "judge-merge", str(tmp / "results.json"),
                            "--model", "m", "--judge", str(tmp / "inside.json"))
        finally:
            globals().update(ROOT=real_root, JUDGE_PROMPT=real_prompt)
        must(code == 0 and out == "1 judge readings merged into inside.json\n",
             f"case 'judge-inside' printed {out!r}")
        # settle: the judge's reading of the crop settles the planted cell in the ledger.
        code, out = run(cmd_settle, "settle", str(chapter), *opts)
        ledger = json.loads((tmp / "ledger.json").read_text(encoding="utf-8"))["settled"]
        must(code == 0 and [e["where"] for e in ledger] == [it["where"]],
             f"case 'settle-file' wrote {ledger} ({code}, {out!r})")
        must(not check_table(broken, "1.1", reading, {"settled": ledger})["fails"],
             "case 'settle-file': the entry does not settle the cell")
        # check: the command reads the ledger and the judge file it is given; a missing one is
        # empty (SE-65).
        why = "settled by an agent, but the judge has not read its crop"
        entry = {**ledger[0], "by": "agent"}
        for name, led, judged, want, text in (
                ("read", [entry], {it["crop"]: {"lines": ["x"]}}, 0, "0 FAIL"),
                ("unread", [entry], {}, 1, why), ("no-judge", [entry], None, 1, why),
                ("no-ledger", None, None, 1, "0 settled in the ledger, 1 FAIL")):
            for path, key, data in ((tmp / "ledger.json", "settled", led),
                                    (tmp / "judge.json", "readings", judged)):
                path.unlink(missing_ok=True)
                if data is not None:
                    path.write_text(json.dumps({key: data}), encoding="utf-8")
            code, out = run(cmd_check, "check", str(chapter), *opts)
            must(code == want and text in out, f"case 'check-{name}' gave {code}, {out!r}")


def words_check(must, seg, empty):
    """SE-55: a table with no number column, checked by its words."""
    master = ("*TABLE 2.1  SKETCH TABLE*\n\n"
              "| TYPE | DOUBLE PROGRESSION | DOUBLE PROGRESSION | TYPE |\n|---|---|---|---|\n"
              "| ![sketch](e.svg) | [START](x.json) ELEMENTS | (1) or (100) | (2) — [m](m.json) |\n"
              "| 19 Eliminations in 3 Stages | | | element B1 |\n")
    segs = [seg("60", 1000, 10, 1060, 50), seg("TABLE 2.1 SKETCH TABLE", 100, 50, 700, 100),
            seg("TYPE", 100, 200, 220, 250), seg("DOUBLE PROGRESSION", 300, 200, 800, 250),
            seg("TYPE", 900, 200, 1020, 250), seg("1", 200, 500, 215, 520),
            seg("START", 450, 450, 600, 500), seg("ELEMENTS", 450, 510, 700, 560),
            seg("(1) or (100)", 750, 450, 1000, 500), seg("(2)", 1050, 450, 1120, 500),
            seg("19 Eliminations", 100, 800, 500, 850), seg("in 3 Stages", 100, 860, 450, 910),
            seg("element B1", 1050, 800, 1350, 850), seg("_", 600, 940, 900, 950)]
    reading = {"crop": "synthetic-words", "size": [1300, 1000], "segments": segs, "dropped": []}

    def check(text=master, rd=reading, led=empty):
        return check_table(text, "2.1", rd, led)

    def edit(old, new, text=master):
        must(text.count(old) == 1, f"bad word case text {old!r}")
        return text.replace(old, new)

    def reread(old, new, box=None):
        out = [dict(s) for s in segs]
        hit = [s for s in out if s["text"] == old]
        must(len(hit) == 1, f"bad word case reading {old!r}")
        hit[0].update(text=new, box=box or hit[0]["box"])
        return {**reading, "segments": out}

    def items(res):
        return [(i["where"], i["master"], i["reading"]) for i in res["items"]
                if i["part"] == "word"]
    clean = check()
    must(not clean["fails"], f"the clean word table failed: {clean['fails']}")
    for case, text, rd in (
            ("word-changed", edit("3 Stages", "3 Stagez"), reading),
            ("word-dropped", edit("ELEMENTS |", "|"), reading),
            ("word-added", edit("| element B1 |", "| element B1 retained |"), reading),
            ("speck-outside", master, reread("1", "1", [150, 380, 165, 400])),
            ("speck-on-edge", master, reread("1", "1", [390, 500, 410, 520]))):
        found = check(text, rd)["fails"]
        must("word" in {f["part"] for f in found}, f"case '{case}' was accepted")
    # The judge: a misread word is offered as the master would print its segment, swapped for
    # the missing word most like it, if at least PAIR_SHARE alike ("Bl" and "B1" are just
    # that), and a speck as nothing, so a speck unlike every missing word takes none of them.
    rd = {**reading, "segments": [seg("x", 600, 780, 615, 795)] + [dict(
        s, text={"in 3 Stages": "in 3 Stagez", "19 Eliminations": "19 Elimination5",
                 "element B1": "element Bl"}.get(s["text"], s["text"])) for s in segs]}
    res = check(rd=rd)
    must(items(res) == [("at (600, 780)", "", "x"),
                        ("at (100, 800)", "19 Eliminations", "19 Elimination5"),
                        ("at (1050, 800)", "element B1", "element Bl"),
                        ("at (100, 860)", "in 3 Stages", "in 3 Stagez")],
         f"case 'word-judge' offered {items(res)}")
    pins = [{"table": "2.1", "part": "word", "where": w, "master": m, "reading": r,
             "scan": "master", "by": "agent", "evidence": "t", "reason": "t"} for w, m, r in items(res)]
    must(not check(rd=rd, led={"settled": pins})["fails"], "case 'word-settled' did not settle")
    for it in res["items"][1:]:
        got, _ = verdict(it, {"readings": {it["crop"]: {"lines": [it["master"]]}}})
        must(got == "master", f"case 'word-judge' read {it['master']!r} as {got}")
    # A word the reading lacks, with no misread to answer for it, is its own item, by count.
    res = check(edit("| element B1 |", "| element B1 retained retained |"))
    must(items(res) == [("not read", "retained retained", "")] and not res["items"][-1]["pieces"],
         f"case 'word-missing' gave {items(res)}")
    # A spanning heading over sub-headings: its words open each cell and print once.
    two = edit("| TYPE | DOUBLE PROGRESSION | DOUBLE PROGRESSION | TYPE |",
               "| TYPE | DOUBLE PROGRESSION START | DOUBLE PROGRESSION END | TYPE |")
    rd = {**reading, "segments": segs + [seg("START", 300, 260, 450, 300),
                                         seg("END", 600, 260, 700, 300)]}
    must(not check(two, rd)["fails"], "case 'word-span' failed")
    # crop-id-rotate: a judge crop cut from a turned reading never shares an id with the same
    # pieces cut unturned, and an unturned reading keeps the id it had before `rotate` existed.
    pc = [[1, 2, 3, 4]]
    old = hashlib.sha256(json.dumps(["c", CROP_PAD, CROP_ZOOM, pc]).encode()).hexdigest()[:16]
    ids = [crop_id({"crop": "c", "rotate": t}, pc) for t in (0, 90, 270)]
    must(ids[0] == old and crop_id({"crop": "c"}, pc) == old and len(set(ids)) == 3,
         f"case 'crop-id-rotate' failed: {ids}")
    # One extra word is one item, and a master word answers for one misread only.
    one = edit("DOUBLE PROGRESSION | TYPE |", "DOUBLE PROGRESSION | |")
    must(items(check(one)) == [("at (100, 200)", "", "TYPE")], "case 'word-count' failed")
    rd = {**reading, "segments": [dict(s, text="TYPF") if s["text"] == "TYPE" else s
                                  for s in segs]}
    got = items(check(one, rd))
    must(got == [("at (100, 200)", "TYPE", "TYPF"), ("at (900, 200)", "", "TYPF")],
         f"case 'word-used' gave {got}")


def parser():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--self-test", action="store_true")
    sp = ap.add_subparsers(dest="cmd")
    for name in ("check", "crops", "settle", "judge-merge", "read", "fixtures", "sideways"):
        p = sp.add_parser(name)
        if name == "crops":
            p.add_argument("outdir")
        if name in ("check", "crops", "settle"):
            p.add_argument("file", nargs="?")
        if name == "check":
            p.add_argument("-v", "--verbose", action="store_true")
        if name == "crops":
            p.add_argument("--plants", action="store_true")
            p.add_argument("--all", action="store_true")
        if name == "judge-merge":
            p.add_argument("results")
            p.add_argument("--model", required=True)
        if name == "read":
            p.add_argument("crop")
            p.add_argument("--rotate", type=int, choices=TURNS, default=0,
                           help="degrees clockwise that turn a sideways crop upright")
            p.add_argument("--cuts", help="TOP:X1,X2,... read below TOP in strips cut at the "
                                          "xs (crop pixels), for columns RapidOCR runs together")
        if name != "read":
            p.add_argument("--table")
            p.add_argument("--crop")
        p.add_argument("--readings")
        p.add_argument("--ledger")
        p.add_argument("--judge")
    return ap


def main(argv):
    args = parser().parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    self_check()
    if args.self_test or not args.cmd:
        print("self-test passed")
        return 0
    if args.cmd == "check":
        return cmd_check(args)
    return {"crops": cmd_crops, "settle": cmd_settle, "judge-merge": cmd_judge_merge,
            "read": cmd_read, "fixtures": cmd_fixtures, "sideways": cmd_sideways}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
