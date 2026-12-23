"""
validate_listing.py - checks a converted program listing against the scan, cell by cell.

    python tools/validate_listing.py --self-test
    python tools/validate_listing.py fixtures        # the real half page and its planted errors
    python tools/validate_listing.py picture 273R --out DIR   # straightened, for a blind reader
    python tools/validate_listing.py place 273R READING.txt   # a reading, put in its columns

Appendix D prints its program on 18 pages scanned sideways (kind `rotated_listing` in
source/page-map.json). Each holds two sheets of line-printer output side by side, L and R. A
line printer puts every character in a cell of one fixed grid, so this tool finds the grid,
straightens the sheet onto it, and compares the text with it:

- ink: a character stands on ink, and a blank does not stand on a character's worth of it;
- sequence: each card's printed name and number follow the card before;
- form: columns 1 to 5 of a card hold only a label, as FORTRAN's fixed form has it;
- reading: every character equals a blind second reading's. Spaces are left out of this one,
  because a reader cannot count them; the ink rule holds the columns;
- shape: a character looks more like the others of its own kind than like any other kind.
  I and 1 count as one kind: this printer's two look the same.

A real difference is settled by an entry in the ledger. An entry that settles nothing fails.
"""
import argparse
import importlib.util
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SCAN = ROOT / "source" / "Peter-Thesis.pdf"
FIXTURES = ROOT / "tests" / "listing"

CW, CH = 20, 32          # one straightened cell, in pixels
NUMBER_BOX = (2045, 230, 2180, 325)    # the page number, printed across the listing: left out
GLYPH_W, GLYPH_H = (3, 20), (12, 26)   # a printed character's size at 300 DPI
BLANK = 18               # less core ink than this is a blank cell
CHARACTER = 40           # this much core ink or more is a character; between, either is allowed
MARGIN = 0.05            # how much better another kind must fit before the shape rule speaks
KIND_MIN = 3             # a kind seen fewer times than this has no average picture
SPARE = 2                # columns past the last letter: a comma or a period is too small to be one
NAME_COLS = 4            # a card opens with its deck's four-character name
FIRST = 10               # the text column where column 1 of the card itself is printed
CARD = re.compile(r"([A-Z][A-Z0-9]{3}) +([0-9]+)(?: |$)")
HALF = re.compile(r"([1-9][0-9]*)([LR])")
LEDGER_KEYS = {"half", "card", "column", "rule", "master", "other", "by", "evidence"}


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ListingError(Exception):
    """The page is not a listing this tool can read."""


# ----------------------------------------------------------------------------
# The picture: a sheet's grid, and the sheet straightened onto it
# ----------------------------------------------------------------------------
def render(index):
    """A listing page at 300 DPI, turned upright, as a grey array."""
    import pymupdf
    pix = pymupdf.open(SCAN)[index].get_pixmap(dpi=300, colorspace=pymupdf.csGRAY)
    page = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width).copy()
    x0, y0, x1, y1 = NUMBER_BOX
    page[y0:y1, x0:x1] = 255
    return np.ascontiguousarray(np.rot90(page, 3))


def glyph_centres(grey):
    """The (x, y) centre of every ink component the size of a character."""
    out = []
    for comp in _load("measure").components(grey < 128):
        (y0, x0), (y1, x1) = comp.min(0), comp.max(0)
        w, h = x1 - x0 + 1, y1 - y0 + 1
        if GLYPH_W[0] <= w <= GLYPH_W[1] and GLYPH_H[0] <= h <= GLYPH_H[1]:
            out.append((x0 + w / 2, y0 + h / 2))
    return np.array(out, float).reshape(-1, 2)


def gutter(centres, width):
    """The x between the two sheets: the widest gap in the middle of the page."""
    x = np.sort(centres[:, 0])
    x = x[(x > 0.36 * width) & (x < 0.61 * width)]
    if len(x) < 2:
        raise ListingError("no characters around the middle of the page")
    k = int(np.argmax(np.diff(x)))
    return (x[k] + x[k + 1]) / 2


def pitch(v, lo, hi):
    """(spacing, strength, offset) of the regular spacing that fits the positions v best."""
    steps = np.arange(lo, hi, 0.01)
    z = np.array([np.exp(2j * np.pi * v / p).mean() for p in steps])
    k = int(np.argmax(abs(z)))
    return steps[k], abs(z[k]), np.angle(z[k]) / (2 * np.pi) * steps[k]


def basis(c, r):
    """The terms of the smooth map from (column, row) to the page: paper bends a little."""
    return np.stack([np.ones_like(c), c, r, c * r / 50, c * c / 50, r * r / 50,
                     c * c * r / 2500, c * r * r / 2500, c ** 3 / 2500, r ** 3 / 2500], 1)


def fit_grid(centres):
    """(x map, y map, columns, rows) of the grid the character centres lie on."""
    x, y = centres.T
    slopes = np.arange(-0.02, 0.0201, 0.0005)
    tilt = max(slopes, key=lambda t: (np.histogram(
        y - t * x, np.arange(y.min() - 80, y.max() + 80, 3))[0].astype(float) ** 2).sum())
    lean = max(slopes[::4], key=lambda q: pitch(x - q * y, 17, 21)[1])
    ph, _, oy = pitch(y - tilt * x, 28, 33)
    pw, _, ox = pitch(x - lean * y, 17.5, 20)
    r, c = np.round((y - tilt * x - oy) / ph), np.round((x - lean * y - ox) / pw)
    r, c = r - r.min(), c - c.min()
    for _ in range(8):
        terms, weight = basis(c, r), np.ones(len(c))
        for _ in range(3):  # a character off the grid pulls less each time
            sx, sy = (np.linalg.lstsq(terms * weight[:, None], v * weight, rcond=None)[0]
                      for v in (x, y))
            off = np.hypot((x - terms @ sx) / pw, (y - terms @ sy) / ph)
            weight = 1 / (1 + (off / 0.15) ** 2)
        dc, dr = np.round((x - terms @ sx) / pw), np.round((y - terms @ sy) / ph)
        if not dc.any() and not dr.any():
            break
        c, r = c + dc, r + dr
    return sx, sy, int(c.max()) + 1, int(r.max()) + 1


def straighten(grey, centres):
    """The sheet's ink (0 to 255) with every cell CW by CH pixels."""
    sx, sy, cols, rows = fit_grid(centres)
    cols += SPARE
    gx, gy = np.meshgrid((np.arange(cols * CW) + 0.5) / CW - 0.5,
                         (np.arange(rows * CH) + 0.5) / CH - 0.5)
    terms = basis(gx.ravel(), gy.ravel())
    x = np.clip(terms @ sx, 0, grey.shape[1] - 1.001)
    y = np.clip(terms @ sy, 0, grey.shape[0] - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = x - x0, y - y0
    ink = np.where(grey < 128, 255.0, 0.0)
    flat = ((ink[y0, x0] * (1 - fx) + ink[y0, x0 + 1] * fx) * (1 - fy)
            + (ink[y0 + 1, x0] * (1 - fx) + ink[y0 + 1, x0 + 1] * fx) * fy)
    return flat.reshape(gx.shape)


def without_border(grey):
    """The page with the ink that touches its edge taken out: the scan's black border."""
    grey, last = grey.copy(), np.array(grey.shape) - 1
    for comp in _load("measure").components(grey < 128):
        if (comp.min(0) == 0).any() or (comp.max(0) == last).any():
            grey[comp[:, 0], comp[:, 1]] = 255
    return grey


def sheets(grey):
    """{"L": sheet, "R": sheet}, straightened."""
    grey = without_border(grey)
    centres = glyph_centres(grey)
    middle = gutter(centres, grey.shape[1])
    left, on_left = centres[:, 0] < middle, np.arange(grey.shape[1]) < middle
    return {"L": trim(straighten(np.where(on_left, grey, 255), centres[left])),
            "R": trim(straighten(np.where(on_left, 255, grey), centres[~left]))}


def trim(sheet):
    """The sheet from the column where the deck names start: specks in the margin come before."""
    inked = core_ink(sheet) >= BLANK
    named = [inked[:, c:c + NAME_COLS].all(1).sum() for c in range(inked.shape[1] - NAME_COLS)]
    return sheet[:, int(np.argmax(named)) * CW:]


def core_ink(sheet):
    """Dark pixels in the middle of each cell, as (rows, columns)."""
    rows, cols = sheet.shape[0] // CH, sheet.shape[1] // CW
    cells = (sheet[:rows * CH, :cols * CW] > 128).reshape(rows, CH, cols, CW)
    return cells[:, 4:28, :, 2:18].sum((1, 3))


# ----------------------------------------------------------------------------
# The text rules
# ----------------------------------------------------------------------------
def card_of(line, row):
    m = CARD.match(line)
    return f"{m.group(1)} {m.group(2)}" if m else f"row {row + 1}"


def place(lines, ink):
    """The sheet row of the text's first line: where most characters stand on ink and fewest
    blanks do."""
    text = np.zeros((len(lines), ink.shape[1]), bool)
    for r, line in enumerate(lines):
        for c, ch in enumerate(line[:ink.shape[1]]):
            text[r, c] = ch != " "
    if len(lines) > len(ink):  # guard: too-long
        raise ListingError("the text has more lines than the sheet has rows")
    scores = []
    for top in range(len(ink) - len(lines) + 1):
        part = ink[top:top + len(lines)]
        scores.append((part[text] >= BLANK).sum() - (part[~text] >= CHARACTER).sum())
    return int(np.argmax(scores))


def ink_items(lines, ink, top):
    """A lone inked cell past the end of a line is a speck, and is not reported; two together,
    or one beside the text, are."""
    for r, line in enumerate(lines):
        row = ink[r + top]
        dark = [bool(n >= CHARACTER) for n in row] + [False] * (len(line) + 1)
        for c in range(max(len(line), len(row))):
            ch = line[c:c + 1].strip()
            if ch and (c >= len(row) or row[c] < BLANK):  # guard: no-ink
                yield card_of(line, r), c + 1, "ink", ch, "blank"
            if not ch and dark[c] and (c <= len(line) or dark[c - 1] or dark[c + 1]):  # guard: extra-ink
                yield card_of(line, r), c + 1, "ink", " ", "ink"
    for r in range(len(ink)):
        named = (ink[r, :NAME_COLS] >= CHARACTER).all()
        if named and not top <= r < top + len(lines):  # guard: outside
            yield f"row {r - top + 1}", 1, "ink", "", "a printed line above or below the text"


def sequence_items(lines, last):
    """last: the (name, number) of the card before, or None. Returns (items, last card)."""
    out = []
    for r, line in enumerate(lines):
        if not line.strip():
            continue
        m = CARD.match(line)
        if not m:  # guard: no-card
            out.append((card_of(line, r), 1, "sequence", line[:8], "no card name and number"))
            continue
        name, number = m.group(1), int(m.group(2))
        want = 1 if last is None or name != last[0] else last[1] + 1
        if last is not None and number != want:  # guard: sequence
            out.append((card_of(line, r), 1, "sequence", str(number), f"{name} {want}"))
        last = (name, number)
    return out, last


def form_items(lines):
    for r, line in enumerate(lines):
        label = line[FIRST - 1:FIRST + 4]
        if label[:1] in ("C", "*"):
            continue
        for k, ch in enumerate(label):
            if ch != " " and not ch.isdigit():  # guard: form
                yield card_of(line, r), FIRST + k, "form", ch, "a digit"


def reading_items(lines, reading):
    """Every difference from the second reading, matched card by card, spaces left out."""
    def cards(rows):
        return [(card_of(x, r), x) for r, x in enumerate(rows) if x.strip()]
    mine, theirs = cards(lines), cards(reading)
    ops = SequenceMatcher(None, [k for k, _ in mine], [k for k, _ in theirs], autojunk=False)
    for op, a1, a2, b1, b2 in ops.get_opcodes():
        if op != "equal":  # guard: cards
            yield (mine[a1][0] if a1 < a2 else theirs[b1][0], 1, "reading",
                   ", ".join(k for k, _ in mine[a1:a2]), ", ".join(k for k, _ in theirs[b1:b2]))
            continue
        for (card, a), (_, b) in zip(mine[a1:a2], theirs[b1:b2]):
            at = [c for c, ch in enumerate(a) if ch != " "]
            a, b = a.replace(" ", ""), b.replace(" ", "")
            for o, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
                if o != "equal":  # guard: reading
                    yield card, at[min(i1, len(at) - 1)] + 1, "reading", a[i1:i2], b[j1:j2]


# ----------------------------------------------------------------------------
# The shape rule
# ----------------------------------------------------------------------------
PAD, SLACK = 4, 3        # a cell's picture has PAD pixels around it; a match may shift by SLACK


def kind(ch):
    return "1" if ch == "I" else ch


def soften(a):
    k = np.exp(-np.arange(-4, 5) ** 2 / (2 * 1.2 ** 2))
    k /= k.sum()
    for axis in (0, 1):
        a = np.apply_along_axis(np.convolve, axis, a, k, "same")
    return a


def pictures(halves):
    """[(half, line, column, character)] and their cell pictures, over every sheet."""
    keys, cells = [], []
    for half, h in halves.items():
        soft = np.pad(soften(h["sheet"]), PAD)
        for r, line in enumerate(h["lines"]):
            for c, ch in enumerate(line):
                y, x = (r + h["top"]) * CH, c * CW
                if ch == " ":
                    continue
                cell = soft[y:y + CH + 2 * PAD, x:x + CW + 2 * PAD]
                if cell.shape == (CH + 2 * PAD, CW + 2 * PAD):
                    keys.append((half, r, c, ch))
                    cells.append(cell)
    return keys, np.array(cells, np.float32)


def distances(cells, averages):
    """How unlike each cell (n, H, W) is to each average (n or 1, k, h, w) at its best shift."""
    h, w = averages.shape[-2:]
    t2 = (averages ** 2).sum((-2, -1))
    best = None
    for dy in range(2 * SLACK + 1):
        for dx in range(2 * SLACK + 1):
            x = cells[:, dy:dy + h, dx:dx + w]
            cross = (np.einsum("nhw,khw->nk", x, averages[0]) if len(averages) == 1
                     else np.einsum("nhw,nkhw->nk", x, averages))
            d = (x ** 2).sum((1, 2))[:, None] + t2 - 2 * cross
            best = d if best is None else np.minimum(best, d)
    return best / np.maximum(t2, (cells ** 2).sum((1, 2))[:, None])


def shape_items(halves):
    """(half, card, column, "shape", character, the kind it looks like) over every sheet."""
    keys, cells = pictures(halves)
    if not keys:
        return
    inner = cells[:, SLACK:-SLACK, SLACK:-SLACK]
    kinds = np.array([kind(ch) for *_, ch in keys])
    known = [k for k in sorted(set(kinds)) if (kinds == k).sum() >= KIND_MIN]
    if len(known) < 2:
        return
    means = np.stack([inner[kinds == k].mean(0) for k in known])
    score = distances(cells, means[None])
    for j, k in enumerate(known):
        mine = np.nonzero(kinds == k)[0]
        # Its own picture is left out of the average it is held against.
        rest = (means[j] * len(mine) - inner[mine]) / (len(mine) - 1)
        score[mine, j] = distances(cells[mine], rest[:, None])[:, 0]
        for n in mine:
            other = min((i for i in range(len(known)) if i != j), key=lambda i: score[n, i])
            if score[n, j] - score[n, other] > MARGIN:  # guard: shape
                half, r, c, ch = keys[n]
                line = halves[half]["lines"][r]
                yield half, card_of(line, r), c + 1, "shape", ch, str(known[other])


# ----------------------------------------------------------------------------
# The check
# ----------------------------------------------------------------------------
def check(halves, ledger):
    """halves: {"273R": {"lines", "reading", "sheet"}} in print order. Returns [FAIL line]."""
    items, last = [], None
    for half, h in halves.items():
        if h["reading"] is None:  # guard: no-reading
            items.append((half, "-", 0, "reading", "", "there is no second reading"))
        ink = core_ink(h["sheet"])
        h["top"] = place(h["lines"], ink)
        found = list(ink_items(h["lines"], ink, h["top"])) + list(form_items(h["lines"]))
        found += reading_items(h["lines"], h["reading"] or [])
        seq, last = sequence_items(h["lines"], last)
        items += [(half, *i) for i in found + seq]
    items += shape_items(halves)
    fails, used = [], set()
    entries = ledger.get("settled", [])
    for n, e in enumerate(entries):
        if set(e) != LEDGER_KEYS or not e["evidence"]:  # guard: ledger
            fails.append(f"FAIL ledger entry {n} is malformed")
            used.add(n)
    for half, card, column, rule, master, other in items:
        key = {"half": half, "card": card, "column": column, "rule": rule, "master": master,
               "other": other}
        hit = [n for n, e in enumerate(entries)
               if n not in used and all(e[k] == v for k, v in key.items())]
        if hit:  # guard: settled
            used.add(hit[0])
        else:
            fails.append(f"FAIL {half} {card} column {column} [{rule}] text {master!r}, "
                         f"{'reading' if rule == 'reading' else 'scan'} {other!r}")
    for n, e in enumerate(entries):
        if n not in used:  # guard: stale
            fails.append(f"FAIL ledger entry {n} ({e['half']} {e['card']}) settles nothing")
    return fails


# ----------------------------------------------------------------------------
# Commands
# ----------------------------------------------------------------------------
def spread(reading, ink):
    """A reading's words put in the columns they are printed in, blank rows kept: each word goes
    to the next run of inked cells of its length."""
    named = [r for r in range(len(ink)) if (ink[r, :NAME_COLS] >= BLANK).all()]
    words = [line.split() for line in reading if line.strip()]
    if len(named) != len(words):
        raise ListingError(f"{len(words)} lines in the reading, {len(named)} on the sheet")
    out = [""] * (named[-1] - named[0] + 1)
    for r, line in zip(named, words):
        cells, runs = np.nonzero(ink[r] >= BLANK)[0], []
        for c in cells:
            if runs and c == runs[-1][-1] + 1:
                runs[-1].append(c)
            else:
                runs.append([c])
        text, k = {}, 0
        for word in line:
            while k < len(runs) and len(runs[k]) != len(word):
                k += 1
            if k == len(runs):
                raise ListingError(f"no place on the sheet for {word!r} of {' '.join(line)!r}")
            text.update(zip(runs[k], word))
            k += 1
        out[r - named[0]] = "".join(text.get(c, " ") for c in range(max(text) + 1))
    return out


def half_page(name):
    """The straightened sheet for a half page such as 273R."""
    m = HALF.fullmatch(name)
    pages = json.loads((ROOT / "source" / "page-map.json").read_text(encoding="utf-8"))["pages"]
    index = [p["index"] for p in pages
             if m and p["printed"] == m.group(1) and p["kind"] == "rotated_listing"]
    if not index:
        raise ListingError(f"{name} is not half of a listing page")
    return sheets(render(index[0]))[m.group(2)]


def read_lines(path):
    return Path(path).read_text(encoding="utf-8").rstrip("\n").split("\n")


def save(sheet, path, zoom=2):
    from PIL import Image
    img = Image.fromarray((255 - sheet).astype(np.uint8))
    img.resize((img.width * zoom, img.height * zoom), Image.LANCZOS).save(path)


def cmd_picture(name, out):
    """The sheet in four overlapping bands, whole width, for a blind reader."""
    sheet = half_page(name)
    rows = sheet.shape[0] // CH
    step = -(-rows // 4)
    for k in range(4):
        band = sheet[max(0, k * step - 1) * CH:((k + 1) * step + 1) * CH]
        save(band, Path(out) / f"{name}-{k + 1}.png")


def fixture():
    return {"lines": read_lines(FIXTURES / "273R.txt"),
            "reading": read_lines(FIXTURES / "273R.reading.txt"), "sheet": half_page("273R")}


def cmd_fixtures():
    ledger = json.loads((FIXTURES / "ledger.json").read_text(encoding="utf-8"))
    plants = json.loads((FIXTURES / "plants.json").read_text(encoding="utf-8"))
    half = fixture()
    fails = check({"273R": half}, ledger)
    print("\n".join(fails) or "273R as printed: clean")
    bad = len(fails)
    for p in plants:
        text = "\n".join(half["lines"])
        if text.count(p["find"]) != 1:
            raise ListingError(f"plant {p['id']} does not match one place")
        lines = text.replace(p["find"], p["put"]).split("\n")
        # With a reading that makes the same mistake, so the rule named has to see it alone.
        reading = lines if p["rule"] != "reading" else half["reading"]
        new = [f for f in check({"273R": dict(half, lines=lines, reading=reading)}, ledger)
               if f.startswith(f"FAIL 273R {p['card']} ") and f"[{p['rule']}]" in f]
        print(f"{p['id']} {p['note']}: {new[0] if new else 'NOT FLAGGED'}")
        bad += not new
    print("fixtures passed" if not bad else f"{bad} FAIL")
    return 1 if bad else 0


def self_test():
    """Every rule catches its planted error, on synthetic sheets; no scan is read."""
    def must(ok, why):
        if not ok:
            raise SystemExit(f"SELF-TEST FAIL: {why}")

    def glyph(ch):
        """A frame with a pattern of its own inside, 14 by 20 pixels."""
        g = np.zeros((20, 14))
        g[:3] = g[-3:] = g[:, :3] = g[:, -3:] = 255
        code = 37 * (ord(kind(ch)) - 30) % 256
        for bit in range(8):
            if code >> bit & 1:
                g[3 + bit // 2 * 4:6 + bit // 2 * 4, 3 + bit % 2 * 4:7 + bit % 2 * 4] = 255
        return g

    def draw(lines, cols=40, rows=2):
        """A straight sheet of the lines, with empty rows above and below."""
        sheet = np.zeros(((len(lines) + 2 * rows) * CH, cols * CW))
        for r, line in enumerate(lines):
            for c, ch in enumerate(line):
                if ch != " ":
                    y, x = (r + rows) * CH + 6, c * CW + 3
                    sheet[y:y + 20, x:x + 14] = glyph(ch)
        return sheet

    left = ["AAAA   9       IF(N0.EQ.10) GO TO 70",
            "AAAA  10    70 N0=N1+N0*(N1-N0)",
            "AAAA  11 C     ANY WORDS, 1.5",
            "AAAA  12       END",
            "",
            "BBBB   1       SUBROUTINE BBBB(N0,N1)",
            "BBBB   2    10 N1=N0+1"]
    right = ["BBBB   3       GO TO 10",
             "BBBB   4  1000 FORMAT(N0,N1,O1,O0,OO)",
             "BBBB   5       END"]

    def run(change=None, sheet=None, reading=None, ledger=None, half="1L"):
        halves = {}
        for name, lines in (("1L", left), ("1R", right)):
            mine = list(lines)
            for old, new in change or [] if name == half else []:
                text = "\n".join(mine)
                must(text.count(old) == 1, f"a case changes {old!r}, which is not there once")
                mine = text.replace(old, new).split("\n")
            halves[name] = {"lines": mine, "sheet": draw(lines), "reading": mine}
        if sheet is not None:
            halves[half]["sheet"] = sheet
        if reading is not None:
            halves[half]["reading"] = reading or None
        return check(halves, ledger or {})

    def only(fails, *parts):
        return len(fails) == 1 and all(p in fails[0] for p in parts)

    must(run() == [], "the clean listing fails")
    # The ink rule, with readings that make the same mistake.
    must(only(run([("+1", "+1X")]), "BBBB 2 column 23 [ink]",
              "'X'", "'blank'"), "case 'no-ink': a character with nothing under it passes")
    must(only(run([("N1=N0+1", "N1=N0+")]), "BBBB 2 column 22 [ink]", "' '", "'ink'"),
         "case 'extra-ink': a dropped last character passes")
    shifted = run([("       END", "        END")])
    must([f"column {c} [ink]" in f for c, f in zip((16, 19), shifted)] == [True, True],
         "case 'column': a line one column to the right passes")
    speck = draw(left)
    speck[2 * CH + 6:2 * CH + 26, 38 * CW + 3:38 * CW + 17] = 255
    must(run(sheet=speck) == [], "case 'speck': a lone speck past the end of a line fails")
    speck[2 * CH + 6:2 * CH + 26, 39 * CW + 3:39 * CW + 17] = 255
    pair = run(sheet=speck)
    must(len(pair) == 2 and "column 39 [ink]" in pair[0] and "column 40 [ink]" in pair[1],
         "case 'pair': two characters past the end of a line pass")
    faint = draw(left)
    y, x = 2 * CH + 4, 14 * CW + 2
    faint[y:y + 1, x:x + 16] = faint[y + 1:y + 2, x:x + 16] = 255
    must(run(sheet=faint) == [], "case 'faint': ink too small for a character counts as one")
    wide = run([("70\n", "70   Z\n")], sheet=draw(left, cols=38))
    must(any("column 40 [ink]" in f for f in wide), "case 'wide': text past the sheet passes")
    above = run([("AAAA   9       IF(N0.EQ.10) GO TO 70\n", "")])
    must(only(above, "row 0 column 1 [ink]", "above or below"),
         "case 'outside': a dropped first line passes")
    try:
        place([""] * 5, np.zeros((4, 9)))
        must(False, "case 'too-long': more lines than the sheet has rows pass")
    except ListingError:
        pass
    # The order of the cards.
    def seq(change, half="1L"):
        return [f for f in run(change, half=half) if "[sequence]" in f]
    must(len(seq([("AAAA  11", "AAAA  17")])) == 2, "case 'sequence': a wrong number passes")
    must(only(seq([("AAAA  11 C     ANY WORDS, 1.5\n", "")]), "'12'", "'AAAA 11'"),
         "case 'dropped': a dropped line passes")
    must(only(seq([("BBBB   1       SUBROUTINE BBBB(N0,N1)\n", "")]), "'2'", "'BBBB 1'"),
         "case 'deck': a new deck that does not start at 1 passes")
    must(only(seq([("BBBB   3       GO TO 10\n", "")], "1R"), "'4'", "'BBBB 3'"),
         "case 'sheets': the numbers are not followed from sheet to sheet")
    must(only(seq([("AAAA  12", "      12")]), "no card name"),
         "case 'no-card': a line with no name and number passes")
    # Columns 1 to 5 of the card.
    def form(change, half="1L"):
        return [f for f in run(change, half=half) if "[form]" in f]
    must(only(form([(" 1000 ", " 1O00 ")], "1R"), "BBBB 4 column 12 [form]", "'O'"),
         "case 'form': a letter in a label passes")
    must(form([("C     ANY", "*     ANY")]) == [], "case 'comment': a comment's star fails")
    # The second reading.
    def read(change):
        text = "\n".join(left)
        for old, new in change:
            text = text.replace(old, new)
        return [f for f in run(reading=text.split("\n")) if "[reading]" in f]
    must(only(read([("(N0,N1)", "(NO,N1)")]), "BBBB 1 column 33 [reading]", "'0'", "'O'"),
         "case 'reading': a character the second reading has otherwise passes")
    must(only(read([("+1", "+12")]), "BBBB 2 column 22", "text ''", "'2'"),
         "case 'reading-end': a character only the second reading has passes")
    must(read([("   70 ", " 70 "), ("  END", "      END")]) == [],
         "case 'spaces': the second reading's spaces count")
    must(only(read([("AAAA  12       END\n", "")]), "AAAA 12 column 1", "'AAAA 12'", "''"),
         "case 'cards': a line the second reading lacks passes")
    must(any("no second reading" in f for f in run(reading=[])),
         "case 'no-reading': a sheet with no second reading passes")
    # The shapes, with a reading that makes the same mistake.
    must(only(run([("(N0,N1)", "(O0,N1)")]), "BBBB 1 column 32 [shape]", "'O'", "'N'"),
         "case 'shape': a wrong character in its place passes")
    must(run([("ANY WORDS", "ANY W0RDS")]) != [], "case 'shape-zero': a 0 for an O passes")
    must(run([("N1=N0+1", "NI=N0+1")]) == [], "case 'one-kind': I for 1 is told apart by shape")
    # The ledger.
    entry = {"half": "1L", "card": "BBBB 2", "column": 23, "rule": "ink", "master": "X",
             "other": "blank", "by": "agent", "evidence": "a worn X"}
    grown = [("+1", "+1X")]
    must(run(grown, ledger={"settled": [entry]}) == [], "case 'settled': an entry settles nothing")
    must(only(run(ledger={"settled": [entry]}), "settles nothing"),
         "case 'stale': an entry that settles nothing passes")
    for bad in ({k: v for k, v in entry.items() if k != "by"}, dict(entry, evidence="")):
        must(any("malformed" in f for f in run(grown, ledger={"settled": [bad]})),
             "case 'ledger': a malformed entry passes")
    must(len(run(grown, ledger={"settled": [entry, entry]})) == 1,
         "case 'twice': one finding uses up two entries")
    # A page from the scanner: tilted, bent, with specks in the margin.
    page = np.full((900, 1900), 255, np.uint8)
    for x0, lines in ((200, left * 3), (1010, right * 6)):
        for r, line in enumerate(lines):
            for c, ch in enumerate(line):
                if ch != " ":
                    y = 60 + 30.4 * r + 0.006 * (x0 + 18.7 * c) + 3 * (c / 40) ** 2
                    x = x0 + 18.7 * c - 0.004 * y + 4 * (r / 20) ** 2
                    y, x = round(y), round(x)
                    page[y:y + 20, x:x + 14][glyph(ch) > 0] = 0
            if r == 7:  # a comma after the widest line
                y, x = round(y), round(x + 18.7)
                page[y + 12:y + 21, x + 3:x + 11] = 0
    for y in (100, 400, 700):
        page[y:y + 16, 40:50] = 0
    page[:, -160:] = page[-40:] = 0  # the scan's black border, close to the text
    both = sheets(page)
    for name, lines in (("L", left * 3), ("R", right * 6)):
        sheet = both[name]
        items = list(ink_items(lines, core_ink(sheet), place(lines, core_ink(sheet))))
        must([i[1:] for i in items] == [(len(lines[7]) + 1, "ink", " ", "ink")],
             f"case 'edge': the comma that ends sheet {name}'s widest line is not in the sheet")
        lines[7] += ","
        items = list(ink_items(lines, core_ink(sheet), place(lines, core_ink(sheet))))
        must(items == [], f"case 'page': sheet {name} is not straightened onto its grid")
        must(spread([" ".join(x.split()) for x in lines], core_ink(sheet)) == lines,
             f"case 'spread': the words of sheet {name} do not go back to their columns")
    for words, why in ((["AAAA 9"], "too few lines"), (["AAAA 9 TOOLONGAWORDFORTHIS"]
                       + ["AAAA 1"] * 5, "a word with no place")):
        try:
            spread(words, core_ink(draw(left)))
            must(False, f"case 'spread': {why} passes")
        except ListingError:
            pass
    try:
        gutter(np.zeros((0, 2)), 100)
        must(False, "case 'gutter': an empty page passes")
    except ListingError:
        pass
    print("self-test passed")
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("fixtures")
    p = sub.add_parser("picture")
    p.add_argument("half")
    p.add_argument("--out", required=True)
    p = sub.add_parser("place")
    p.add_argument("half")
    p.add_argument("reading")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.cmd is None:
        ap.error("say what to do: fixtures, picture, place or --self-test")
    if not SCAN.is_file():
        print(f"no scan at {SCAN.relative_to(ROOT).as_posix()}: run python tools/fetch_scan.py")
        return 2
    if a.cmd == "fixtures":
        return cmd_fixtures()
    if a.cmd == "picture":
        cmd_picture(a.half, a.out)
    else:
        print("\n".join(spread(read_lines(a.reading), core_ink(half_page(a.half)))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
