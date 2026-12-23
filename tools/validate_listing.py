"""
validate_listing.py - checks a converted program listing against the scan, cell by cell.

    python tools/validate_listing.py --self-test
    python tools/validate_listing.py fixtures        # the real half page and its planted errors
    python tools/validate_listing.py picture 273R --out DIR   # straightened, for a blind reader
    python tools/validate_listing.py picture 258 --out DIR    # the same, with its rows numbered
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

Appendix C prints four more pages of the same printer's output upright: input decks and a list of
file records, the pages of UPRIGHT. Each is one sheet, named by its page number, and a cell of it
is a row and a column of the paper. They hold no FORTRAN cards, so the sequence and form rules do
not apply. They have no deck names either, so any mark the size of a character on a blank cell is
reported, wherever it stands, which catches a dropped row and a character left out of one.

A real difference is settled by an entry in the ledger. An entry that settles nothing fails.
A shape just under the limit may have an entry and needs none, because two computers can put the
same character on either side of the limit.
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
ACROSS, DOWN = (17.5, 20), (28, 33)    # the printed spacing of columns and of rows, likewise
# The upright pages: each one's crop in tools/measure.py CROPS, and the boxes (x0, y0, x1, y1) in
# that crop's pixels that hold a drawing or handwriting between the lines, left out.
UPRIGHT = {
    "258": ("appendix-c-input-1-2", ((1565, 1215, 1920, 2270), (1130, 1612, 1920, 2270))),
    "259": ("appendix-c-input-3", ((1000, 1481, 1970, 2510),)),
    "261": ("appendix-c-files-1", ((280, 112, 540, 560), (853, 856, 1420, 1035))),
    "262": ("appendix-c-files-2", ((307, 600, 622, 865),)),
}
# They are reproduced at sizes of their own, so the limits are wider.
UPRIGHT_GLYPH = (4, 26), (12, 34)
UPRIGHT_ACROSS, UPRIGHT_DOWN = (17.5, 25), (28, 40)
PEN_LINE = 45            # a level run of ink this long is a drawn line: a character is under 27
BLANK = 18               # less core ink than this is a blank cell
CHARACTER = 40           # this much core ink or more is a character; between, either is allowed
MARGIN = 0.05            # how much better another kind must fit before the shape rule speaks
NEAR = 0.001             # a score this little under MARGIN can be over it on another computer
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


SETTLERS = _load("validate_prose").SETTLERS   # who may settle a difference: one list for all


class ListingError(Exception):
    """The page is not a listing this tool can read."""


# ----------------------------------------------------------------------------
# The picture: a sheet's grid, and the sheet straightened onto it
# ----------------------------------------------------------------------------
def scanned(index):
    """A page of the scan at 300 DPI, as a grey array."""
    import pymupdf
    pix = pymupdf.open(SCAN)[index].get_pixmap(dpi=300, colorspace=pymupdf.csGRAY)
    return np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width).copy()


def render(index):
    """A sideways listing page, turned upright, without its page number."""
    page = scanned(index)
    x0, y0, x1, y1 = NUMBER_BOX
    page[y0:y1, x0:x1] = 255
    return np.ascontiguousarray(np.rot90(page, 3))


def glyph_centres(grey, width=GLYPH_W, height=GLYPH_H):
    """The (x, y) centre of every ink component the size of a character."""
    out = []
    for comp in _load("measure").components(grey < 128):
        (y0, x0), (y1, x1) = comp.min(0), comp.max(0)
        w, h = x1 - x0 + 1, y1 - y0 + 1
        if width[0] <= w <= width[1] and height[0] <= h <= height[1]:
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


def fit_grid(centres, across=ACROSS, down=DOWN):
    """(x map, y map, columns, rows) of the grid the character centres lie on."""
    x, y = centres.T
    slopes = np.arange(-0.02, 0.0201, 0.0005)
    tilt = max(slopes, key=lambda t: (np.histogram(
        y - t * x, np.arange(y.min() - 80, y.max() + 80, 3))[0].astype(float) ** 2).sum())
    lean = max(slopes[::4], key=lambda q: pitch(x - q * y, across[0] - 0.5, across[1] + 1)[1])
    ph, _, oy = pitch(y - tilt * x, *down)
    pw, _, ox = pitch(x - lean * y, *across)
    r, c = np.round((y - tilt * x - oy) / ph), np.round((x - lean * y - ox) / pw)
    r, c = r - r.min(), c - c.min()
    for _ in range(8):
        terms, weight = basis(c, r), np.ones(len(c))
        for _ in range(3):  # a character off the grid pulls less each time
            sx, sy = (np.linalg.lstsq(terms * weight[:, None], v * weight, rcond=None)[0]
                      for v in (x, y))
            off = np.hypot((x - terms @ sx) / pw, (y - terms @ sy) / ph)
            weight = 1 / (1 + (off / 0.15) ** 2)
        c = c + np.round((x - terms @ sx) / pw)
        r = r + np.round((y - terms @ sy) / ph)
    return sx, sy, int(c.max()) + 1, int(r.max()) + 1


def straighten(grey, centres, across=ACROSS, down=DOWN):
    """The sheet's ink (0 to 255) with every cell CW by CH pixels."""
    sx, sy, cols, rows = fit_grid(centres, across, down)
    cols += SPARE
    gx, gy = np.meshgrid((np.arange(cols * CW) + 0.5) / CW - 0.5,
                         (np.arange(rows * CH) + 0.5) / CH - 0.5)
    terms = basis(gx.ravel(), gy.ravel())
    return sample(np.where(grey < 128, 255.0, 0.0), terms @ sx, terms @ sy).reshape(gx.shape)


def sample(ink, x, y):
    """The ink at points between pixels, by their distance to the four pixels around them. A
    point off the page takes the nearest pixels on it."""
    x = np.clip(x, 0, ink.shape[1] - 1.001)
    y = np.clip(y, 0, ink.shape[0] - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = x - x0, y - y0
    return ((ink[y0, x0] * (1 - fx) + ink[y0, x0 + 1] * fx) * (1 - fy)
            + (ink[y0 + 1, x0] * (1 - fx) + ink[y0 + 1, x0 + 1] * fx) * fy)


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


def without_lines(grey):
    """The page with every level run of ink PEN_LINE long or longer taken out."""
    grey = grey.copy()
    for row in grey:
        edges = np.flatnonzero(np.diff(np.concatenate([[False], row < 128, [False]])))
        for start, end in zip(edges[::2], edges[1::2]):
            if end - start >= PEN_LINE:  # guard: pen-line
                row[start:end] = 255
    return grey


def upright_sheet(name, lines=False):
    """An upright page's one sheet, straightened: its crop, without the drawings. Long level lines
    drawn through the text are taken out for the rules; lines=True keeps them, for a reader."""
    crop, boxes = UPRIGHT[name]
    index, x, y, w, h = _load("measure").CROPS[crop]
    grey = scanned(index)[y:y + h, x:x + w].copy()
    for x0, y0, x1, y1 in boxes:
        grey[y0:y1, x0:x1] = 255
    plain = without_lines(grey)
    return straighten(grey if lines else plain, glyph_centres(plain, *UPRIGHT_GLYPH),
                      UPRIGHT_ACROSS, UPRIGHT_DOWN)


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


def ink_items(lines, ink, top, upright=False):
    """A lone inked cell past the end of a line is a speck, and is not reported; two together,
    or one beside the text, are. Above and below the text, a row that starts with a deck name is.
    An upright page has no deck names, and rows of single digits set apart, so there each inked
    cell is reported, wherever it stands."""
    for r, line in enumerate(lines):
        row = ink[r + top]
        dark = [bool(n >= CHARACTER) for n in row] + [False] * (len(line) + 1)
        for c in range(max(len(line), len(row))):
            ch = line[c:c + 1].strip()
            if ch and (c >= len(row) or row[c] < BLANK):  # guard: no-ink
                yield card_of(line, r), c + 1, "ink", ch, "blank"
            if not ch and dark[c] and (upright or c <= len(line)
                                       or dark[c - 1] or dark[c + 1]):  # guard: extra-ink
                yield card_of(line, r), c + 1, "ink", " ", "ink"
    for r in range(len(ink)):
        if top <= r < top + len(lines):
            continue
        if upright:  # guard: outside-upright
            for c in np.flatnonzero(ink[r] >= CHARACTER):
                yield f"row {r - top + 1}", int(c) + 1, "ink", " ", "ink"
        elif (ink[r, :NAME_COLS] >= BLANK).all():  # guard: outside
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
    ops = SequenceMatcher(None, [k for k, _ in mine], [k for k, _ in theirs])
    for op, a1, a2, b1, b2 in ops.get_opcodes():
        if op != "equal":  # guard: cards
            yield (mine[a1][0] if a1 < a2 else theirs[b1][0], 1, "reading",
                   ", ".join(k for k, _ in mine[a1:a2]), ", ".join(k for k, _ in theirs[b1:b2]))
            continue
        for (card, a), (_, b) in zip(mine[a1:a2], theirs[b1:b2]):
            at = [c for c, ch in enumerate(a) if ch != " "]
            a, b = a.replace(" ", ""), b.replace(" ", "")
            for o, i1, i2, j1, j2 in SequenceMatcher(None, a, b).get_opcodes():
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
    h, w = averages.shape[2:]
    t2 = (averages ** 2).sum((2, 3))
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
    """(how much better the other kind fits, (half, card, column, "shape", character, the kind it
    looks like)) for each character over every sheet that is over MARGIN or within NEAR of it."""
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
        mine = np.flatnonzero(kinds == k)
        # Its own picture is left out of the average it is held against.
        rest = (means[j] * len(mine) - inner[mine]) / (len(mine) - 1)
        score[mine, j] = distances(cells[mine], rest[:, None]).ravel()
        for n in mine:
            other = min((i for i in range(len(known)) if i != j), key=lambda i: score[n, i])
            by = score[n, j] - score[n, other]
            if by > MARGIN - NEAR:  # guard: near
                half, r, c, ch = keys[n]
                line = halves[half]["lines"][r]
                yield by, (half, card_of(line, r), c + 1, "shape", ch, str(known[other]))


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
        found = list(ink_items(h["lines"], ink, h["top"], half in UPRIGHT))
        if half not in UPRIGHT:  # guard: upright
            seq, last = sequence_items(h["lines"], last)
            found += [*form_items(h["lines"]), *seq]
        found += reading_items(h["lines"], h["reading"] or [])
        items += [(half, *i) for i in found]
    shapes = list(shape_items(halves))
    items += [item for by, item in shapes if by > MARGIN]  # guard: shape
    # An entry may settle one of these, and none has to.
    near = [item for by, item in shapes if by <= MARGIN]
    fails, used = [], set()
    entries = ledger.get("settled", [])
    for n, e in enumerate(entries):
        if set(e) != LEDGER_KEYS or not e["evidence"]:  # guard: ledger
            fails.append(f"FAIL ledger entry {n} is malformed")
            used.add(n)
        elif not isinstance(e["by"], str) or e["by"] not in SETTLERS:  # guard: ledger-by
            fails.append(f"FAIL ledger entry {n} is by {e['by']!r}, not one of "
                         f"{', '.join(sorted(SETTLERS))}")
            used.add(n)
    for item in items + near:
        half, card, column, rule, master, other = item
        key = {"half": half, "card": card, "column": column, "rule": rule, "master": master,
               "other": other}
        hit = [n for n, e in enumerate(entries)
               if n not in used and all(e[k] == v for k, v in key.items())]
        if hit:  # guard: settled
            used.add(hit[0])
        elif item not in near:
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
        cells, runs = np.flatnonzero(ink[r] >= BLANK), []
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


def half_page(name, drawn=None):
    """The straightened sheet for a half page such as 273R, or for an upright page such as 258.
    drawn: a dict that keeps each sideways page's two sheets between calls, for a caller that
    wants both: drawing a page takes seconds."""
    if name in UPRIGHT:
        return upright_sheet(name)
    drawn = {} if drawn is None else drawn
    m = HALF.fullmatch(name)
    pages = json.loads((ROOT / "source" / "page-map.json").read_text(encoding="utf-8"))["pages"]
    index = {p["printed"]: p["index"] for p in pages if p["kind"] == "rotated_listing"}
    if not m or m.group(1) not in index:
        raise ListingError(f"{name} is not half of a listing page")
    if m.group(1) not in drawn:
        drawn[m.group(1)] = sheets(render(index[m.group(1)]))
    return drawn[m.group(1)][m.group(2)]


def read_lines(path):
    return Path(path).read_text(encoding="utf-8").rstrip("\n").split("\n")


def save(sheet, path, first=None):
    """The sheet as a picture, black on white and twice its size. first: the number of its first
    row, to print each row's number in a margin on the left."""
    from PIL import Image, ImageDraw
    img = Image.fromarray((255 - sheet).astype(np.uint8))
    img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)
    if first is not None:
        page = Image.new("L", (img.width + 100, img.height), 200)
        page.paste(img, (100, 0))
        pen = ImageDraw.Draw(page)
        for r in range(img.height // (2 * CH)):
            pen.text((10, r * 2 * CH + 16), str(first + r), fill=0, font_size=32)
        img = page
    img.save(path)


def cmd_picture(name, out):
    """The sheet in four overlapping bands, whole width, for a blind reader. An upright page's
    rows are numbered, since a line there can be blank or hold one digit."""
    sheet = upright_sheet(name, lines=True) if name in UPRIGHT else half_page(name)
    rows = sheet.shape[0] // CH
    step = -(-rows // 4)
    for k in range(4):
        first = max(0, k * step - 1)
        band = sheet[first * CH:((k + 1) * step + 1) * CH]
        save(band, Path(out) / f"{name}-{k + 1}.png", first + 1 if name in UPRIGHT else None)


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


def self_test_geometry(must):
    """Each step from the scan to the straight sheet, on inputs whose answer is known exactly."""
    def blocks(shape, *parts):
        """A white page with a block of one grey level at each (y, x, height, width, level)."""
        page = np.full(shape, 255, np.uint8)
        for y, x, h, w, level in parts:
            page[y:y + h, x:x + w] = level
        return page

    # Kept: the smallest and the largest character, one as light as ink can be. Dropped: one
    # pixel smaller or larger each way, and a block one level too light.
    page = blocks((120, 200), (5, 10, 12, 3, 0), (5, 30, 26, 20, 127), (5, 70, 12, 2, 0),
                  (5, 90, 12, 21, 0), (50, 10, 11, 3, 0), (50, 30, 27, 3, 0), (50, 60, 12, 5, 128))
    must(sorted(map(tuple, glyph_centres(page))) == [(11.5, 11.0), (40.0, 18.0)],
         "case 'centres': the characters or their centres are wrong")
    must(glyph_centres(blocks((40, 40))).shape == (0, 2), "case 'centres': a blank page")
    # The columns at 20, 36, 61 and 90 lie outside the middle, and would give a wider gap.
    dots = np.array([[x, 0] for x in (90, 61, 20, 45, 36, 50, 55)], float)
    must(gutter(dots, 100) == 47.5, "case 'gutter': the gap is not the widest in the middle")
    must(gutter(np.array([[40.0, 0], [50, 0]]), 100) == 45, "case 'gutter': two characters fail")
    try:
        gutter(np.array([[50.0, 0]]), 100)
        must(False, "case 'gutter': a page with nothing to split passes")
    except ListingError as e:
        must(str(e) == "no characters around the middle of the page", "case 'gutter': the words")
    must(np.allclose(pitch(3 + 19.03 * np.arange(40), 17, 21), (19.03, 1, 3), atol=1e-6, rtol=0),
         "case 'pitch': a regular spacing is not found")
    must(np.allclose(basis(np.array([10.0]), np.array([20.0])),
                     [[1, 10, 20, 4, 2, 8, 0.8, 1.6, 0.4, 3.2]], atol=1e-12, rtol=0),
         "case 'basis': a term of the map is wrong")
    # A grid tilted, leaning and bent by half a cell, every 37th character off it.
    c, r = (v.ravel().astype(float) for v in np.meshgrid(np.arange(60), np.arange(40)))
    x = 300 + 18.7 * c + 0.37 * r + 8 * ((c - 30) / 30) ** 2 + 6 * (r / 40) ** 3
    y = 200 + 30.4 * r + 0.22 * c + 16 * ((r - 20) / 20) ** 2 - 5 * (c / 60) ** 3
    x[::37] += 5
    y[::37] -= 7
    sx, sy, cols, rows = fit_grid(np.stack([x, y], 1))
    must((cols, rows) == (60, 40), "case 'grid': the grid's size is wrong")
    at = basis(np.array([0.0, 59, 0, 59, 30]), np.array([0.0, 0, 39, 39, 20]))
    must(np.allclose(at @ sx, [308.00578, 1410.77817, 327.99481, 1430.76807, 869.15324],
                     rtol=0, atol=1e-4)
         and np.allclose(at @ sy, [215.99191, 224.2222, 1400.03489, 1408.26396, 813.97046],
                         rtol=0, atol=1e-4),
         f"case 'grid': the map is not the one on record: {at @ sx}, {at @ sy}")
    # Lines that sag by most of a line on the right: the first guess at their rows is wrong.
    x, y = 300 + 18.7 * c + 0.37 * r, 200 + 30.4 * r + 0.22 * c + 28 * (c / 60) ** 2
    sx, sy, cols, rows = fit_grid(np.stack([x, y], 1))
    must((cols, rows) == (60, 40) and np.allclose(basis(c, r) @ sy, y, rtol=0, atol=1e-6),
         "case 'sag': sagging lines are not followed")
    # Between pixels, by hand; then off the page on each side, and off one that is not square.
    ink = np.array([[0.0, 10, 20], [40, 80, 160], [5, 6, 7]])
    got = sample(ink, np.array([0.25, 1.5, -9, 99, 1, 1]), np.array([0.5, 1.25, 1, 1, -9, 99]))
    must(np.allclose(got, [26.25, 91.625, 40, 159.92, 10, 6.074], atol=1e-9, rtol=0),
         f"case 'sample': the ink between pixels is wrong: {got}")
    got = [sample(a, np.array([0.0]), np.array([99.0]))[0] for a in (ink[:2], ink[:, :2])]
    must(np.allclose(got, [39.96, 5.035], atol=1e-9, rtol=0),
         f"case 'sample': a page's height is not its own: {got}")
    # A straight grid: every character lands in its cell at full strength, half a pixel up and
    # left of the middle, because a centre is measured from the character's outer edges.
    page = blocks((600, 700), *((40 + 32 * r, 30 + 19 * c, 21, 13, 127)
                                for r in range(12) for c in range(30)))
    page[page == 255] = 128
    sheet = straighten(page, glyph_centres(page))
    must(sheet.shape == (12 * 32, 32 * 20), "case 'straighten': the sheet's size")
    must(sheet.max() == 255 and sheet.min() == 0, "case 'straighten': the ink's strength")
    cells = sheet[:, :30 * CW].reshape(12, CH, 30, CW)
    for k, axis in ((CH, (0, 2, 3)), (CW, (0, 1, 2))):
        middle = (cells.sum(axis) * np.arange(k)).sum() / cells.sum()
        must(abs(middle - k / 2 + 1) < 0.05, "case 'straighten': characters are off centre by "
             f"{middle - (k - 1) / 2}")
    # Only what touches an edge goes, and only if it is dark enough to be ink.
    inside = [(1, 20, 5, 5, 0), (20, 1, 5, 5, 0), (34, 20, 5, 5, 0), (20, 54, 5, 5, 0),
              (0, 45, 5, 5, 128)]
    edge = [(0, 10, 5, 5, 0), (10, 0, 5, 5, 127), (35, 10, 5, 5, 0), (10, 55, 5, 5, 0)]
    page = blocks((40, 60), *inside, *edge)
    before = page.copy()
    must((without_border(page) == blocks((40, 60), *inside)).all(),
         "case 'border': the wrong ink is taken off")
    must((page == before).all(), "case 'border': the page itself is changed")
    # A cell counts its middle, 24 by 16 pixels, and only what is darker than half.
    sheet = np.zeros((CH, 2 * CW))
    sheet[:, :CW] = 129
    sheet[:, CW:] = 128
    must(core_ink(sheet).tolist() == [[24 * 16, 0]], "case 'core': a cell's ink is miscounted")
    corners = np.zeros((CH, CW))
    corners[[3, 28], :] = corners[:, [1, 18]] = 255
    must(core_ink(corners).tolist() == [[0]], "case 'core': ink outside the middle counts")
    corners[4, 2] = corners[27, 17] = 255
    must(core_ink(corners).tolist() == [[2]], "case 'core': the middle's corners do not count")
    # The names start at column 5 here, with the least ink a character can have.
    sheet = np.zeros((2 * CH, 12 * CW))
    for c in range(5, 5 + NAME_COLS):
        for r in range(2):
            sheet[r * CH + 10, c * CW + 2:c * CW + 18] = 255
            sheet[r * CH + 11, c * CW + 2:c * CW + 2 + BLANK - 16] = 255
    must((trim(sheet) == sheet[:, 5 * CW:]).all(), "case 'trim': the sheet starts elsewhere")
    # The page as the scan gives it, with a stand-in for the PDF reader.
    raw = np.arange(2200 * 1700, dtype=np.uint32).astype(np.uint8).reshape(2200, 1700)
    raw = np.pad(raw, ((0, 0), (0, 850)))
    asked = []

    class Reader:
        csGRAY = "grey"

        @staticmethod
        def open(path):
            must(path == SCAN, "case 'render': another file is opened")
            return {7: Reader}

        @staticmethod
        def get_pixmap(**how):
            asked.append(how)
            return type("Pix", (), {"samples": raw.tobytes(), "height": 2200, "width": 2550})
    held = sys.modules.get("pymupdf")
    sys.modules["pymupdf"] = Reader
    try:
        got = render(7)
    finally:
        if held is None:
            del sys.modules["pymupdf"]
        else:
            sys.modules["pymupdf"] = held
    must(asked == [{"dpi": 300, "colorspace": "grey"}], "case 'render': the wrong DPI or colours")
    want = raw.copy()
    want[230:325, 2045:2180] = 255  # NUMBER_BOX
    must((got == np.rot90(want, 3)).all(), "case 'render': the page is not turned upright")


def self_test_upright(must):
    """The upright pages: which of the scan is read, what is left out, and the wider print."""
    # Each page's crop is one the scan has, and its boxes lie inside it.
    crops = _load("measure").CROPS
    must(sorted(UPRIGHT) == ["258", "259", "261", "262"], f"case 'upright-pages': {sorted(UPRIGHT)}")
    for crop, boxes in UPRIGHT.values():
        must(crop in crops and all(0 <= x0 < x1 <= crops[crop][3] and 0 <= y0 < y1 <= crops[crop][4]
                                   for x0, y0, x1, y1 in boxes), f"case 'upright-pages': {crop}")
    # A level run of 45 dark pixels is a drawn line, at a row's end or after a letter too; one of
    # 44 is not.
    page = np.full((4, 60), 255, np.uint8)
    page[3, 2:5] = page[3, 10:55] = 127
    page[0, 3:48] = page[1, 15:] = page[2, 3:47] = 127
    page[2, 47:] = 128
    want, before = np.full((4, 60), 255, np.uint8), page.copy()
    want[2], want[3, 2:5] = page[2], 127
    must((without_lines(page) == want).all(), "case 'pen': the wrong ink is taken out")
    must((page == before).all(), "case 'pen': the page itself is changed")
    # Characters as large as the upright pages print them, and one pixel past each limit.
    page = np.full((60, 200), 255, np.uint8)
    for x, (w, h) in zip((5, 25, 60, 100, 140), ((4, 12), (26, 34), (3, 20), (27, 20), (10, 35))):
        page[10:10 + h, x:x + w] = 0
    page[2:13, 180:190] = 0
    must(np.allclose(sorted(map(tuple, glyph_centres(page, *UPRIGHT_GLYPH))), [(7, 16), (38, 27)]),
         f"case 'upright-glyphs': {glyph_centres(page, *UPRIGHT_GLYPH)}")
    # The widest and the narrowest print the limits allow for, straightened onto its grid.
    for dx, dy in ((17.6, 28.2), (24.8, 39.6)):
        c, r = (v.ravel().astype(float) for v in np.meshgrid(np.arange(60), np.arange(40)))
        found = fit_grid(np.stack([90 + dx * c, 70 + dy * r], 1), UPRIGHT_ACROSS, UPRIGHT_DOWN)
        must(found[2:] == (60, 40)
             and np.allclose(basis(c, r) @ found[0], 90 + dx * c, rtol=0, atol=1e-6)
             and np.allclose(basis(c, r) @ found[1], 70 + dy * r, rtol=0, atol=1e-6),
             f"case 'upright-grid': print {dx} by {dy} is not followed")
    # The crop, without its boxes; the pen's line stays for a reader and goes for the rules.
    scan = np.full((900, 1300), 255, np.uint8)
    for r in range(12):
        for c in range(30):
            y, x = 100 + 36 * r, 200 + 23 * c
            scan[y:y + 24, x:x + 16] = 0
    scan[150, 190:860] = 0
    scan[200:300, 1000:1100] = scan[60:70, 300:310] = 0
    scan[700:724, 300:316] = scan[200:224, 1200:1216] = 0    # print below and beside the crop
    kept, asked = dict(globals()), []

    class Measure:
        CROPS = {"a-crop": (9, 150, 80, 1000, 500)}
        components = staticmethod(_load("measure").components)
    globals().update(_load=lambda name: {"measure": Measure}[name],
                     scanned=lambda index: asked.append(index) or scan,
                     UPRIGHT={"9": ("a-crop", ((840, 110, 960, 230),))})
    before = scan.copy()
    try:
        plain, pen = upright_sheet("9"), upright_sheet("9", lines=True)
    finally:
        globals().update(kept)
    must(asked == [9, 9] and (scan == before).all(), "case 'upright-page': the wrong page")
    must(plain.shape == pen.shape and plain.shape[0] == 12 * CH, "case 'upright-size': "
         f"{plain.shape}, {pen.shape}")
    ink = core_ink(plain)
    must((ink[:, :30] > CHARACTER).all() and not ink[:, 30:].any(),
         "case 'upright-sheet': a character is lost, or a box's drawing is kept")
    gap = [sheet[CH:2 * CH, CW - 1].max() for sheet in (plain, pen)]
    must(gap[0] < 30 and gap[1] > 60, f"case 'upright-pen': the line between letters: {gap}")
    # The card rules leave an upright page alone; the others do not.
    lines = ["12  34", "", "", "5"]
    sheet = np.zeros((4 * CH, 8 * CW))
    for r, c in ((0, 0), (0, 1), (0, 4), (0, 5), (3, 0)):
        sheet[r * CH + 6:r * CH + 26, c * CW + 3:c * CW + 17] = 255

    def found(half="258", lines=lines, reading=("12 34", "", "", "5")):
        return check({half: {"lines": lines, "sheet": sheet, "reading": list(reading)}}, {})
    must(found() == [], f"case 'upright-check': {found()}")
    must([f for f in found("1L") if "[sequence]" in f], "case 'upright-check': a half page passes")
    must(found(lines=["12  34", "", "", "57"]) == [
        "FAIL 258 row 4 column 2 [ink] text '7', scan 'blank'",
        "FAIL 258 row 4 column 2 [reading] text '7', reading ''"],
        f"case 'upright-check': {found(lines=['12  34', '', '', '57'])}")
    # A character's worth of ink on the row right under the text is reported; a little less is not.
    ink = np.zeros((4, 8), int)
    ink[0, 0], ink[1, 2], ink[3, 4] = 200, CHARACTER, CHARACTER - 1
    must(list(ink_items(["1"], ink, 0, True)) == [("row 2", 3, "ink", " ", "ink")],
         f"case 'upright-under': {list(ink_items(['1'], ink, 0, True))}")
    # A row of single digits set apart, blank in the text: each is reported, and on a page with
    # deck names each is a speck.
    ink = np.zeros((2, 8), int)
    ink[0, 0] = ink[1, 2] = ink[1, 5] = 200
    got = [list(ink_items(["1", ""], ink, 0, upright)) for upright in (True, False)]
    must(got == [[("row 2", 3, "ink", " ", "ink"), ("row 2", 6, "ink", " ", "ink")], []],
         f"case 'upright-lone': {got}")
    # A last or first row left out of both the text and the reading, one character or two.
    for left, want in ((["12  34"], [(4, 1)]), (["5"], [(-2, 1), (-2, 2), (-2, 5), (-2, 6)])):
        got = found(lines=left, reading=left)
        must(got == [f"FAIL 258 row {r} column {c} [ink] text ' ', scan 'ink'" for r, c in want],
             f"case 'upright-outside': {got}")
    must(found(reading=("12 34", "", "5")) == [
        "FAIL 258 row 4 column 1 [reading] text 'row 4', reading 'row 3'"],
        f"case 'upright-check': {found(reading=('12 34', '', '5'))}")


def self_test_rules(must):
    """The rules' limits, to the pixel, and their reports, to the letter."""
    def same(got, want, name):
        must(got == want, f"case '{name}': {got} is not {want}")

    # Which row the text starts on. 18 is the least ink a character has, 40 the most a blank has.
    def top(line, *rows):
        return place([line], np.array(rows))
    same(top("AB", [17, 17, 0], [18, 18, 0]), 1, "place: a faint character")
    same(top("A", [50, 40], [50, 39]), 1, "place: a dark blank")
    same(top("A B", [50, 50, 50], [50, 0, 50]), 1, "place: a blank inside the line")
    same(top("ABCDEFGH", [50] * 4 + [0] * 4 + [50, 0, 0, 0], [50] * 12), 1, "place: the score")
    try:
        place([""] * 3, np.zeros((2, 4)))
    except ListingError as e:
        same(str(e), "the text has more lines than the sheet has rows", "place: too long")

    def inked(line, *rows, at=0):
        return list(ink_items([line], np.array(rows), at))
    same(inked("A C", [50, 40, 50]), [("row 1", 2, "ink", " ", "ink")], "ink: a dark blank")
    same(inked("A C", [18, 39, 17]), [("row 1", 3, "ink", "C", "blank")], "ink: a faint character")
    same(inked("A", [50, 0, 0, 50]), [], "ink: a speck in the last column")
    same(inked("", [0, 0, 50]), [], "ink: a speck by an empty line")
    same(inked("AAAA", [50, 50, 50, 18], [50] * 4, [50, 50, 50, 17], at=1),
         [("row 0", 1, "ink", "", "a printed line above or below the text")], "ink: a line above")

    same(sequence_items(["AAAA   1 X", "", "      12       END", "AAAA   3"], None),
         ([("row 3", 1, "sequence", "      12", "no card name and number"),
           ("AAAA 3", 1, "sequence", "3", "AAAA 2")], ("AAAA", 3)), "sequence")
    # Columns 1 to 5 of the card are the text's columns 10 to 14; column 6 marks a continuation.
    same(list(form_items(["AAAA   1 C", "AAAA   2 X234YZ"])),
         [("AAAA 2", 10, "form", "X", "a digit"), ("AAAA 2", 14, "form", "Y", "a digit")], "form")
    one, two, three, four = (f"AAAA   {n} X{n}" for n in (1, 2, 3, 4))
    same(list(reading_items([one, four], [one, two, three, "AAAA   4 X5"])),
         [("AAAA 2", 1, "reading", "", "AAAA 2, AAAA 3"), ("AAAA 4", 11, "reading", "4", "5")],
         "reading: lines only the reading has")
    same(list(reading_items([one, two, three, four], [one, four])),
         [("AAAA 2", 1, "reading", "AAAA 2, AAAA 3", "")], "reading: lines only the text has")

    # The shapes. A dot spreads by a bell curve 9 pixels wide, and no ink is lost.
    dot = np.zeros((15, 15))
    dot[7, 7] = 1
    curve = np.array([0, 0, 0, 0.0012854, 0.0146086, 0.0829072, 0.2349537, 0.3324903])
    curve = np.concatenate([curve, curve[-2::-1]])
    must(np.allclose(soften(dot), np.outer(curve, curve), rtol=0, atol=1e-6),
         "case 'soften': a dot does not spread as on record")
    sheet = np.arange(2 * CH * 3 * CW, dtype=float).reshape(2 * CH, 3 * CW) % 251
    keys, cells = pictures({"1L": {"sheet": sheet, "lines": [" B"], "top": 1}})
    want = np.pad(soften(sheet), 4)[32:32 + 40, 20:20 + 28].astype(np.float32)
    must(keys == [("1L", 0, 1, "B")] and (cells == want).all(), "case 'pictures': the wrong cell")
    # Unlikeness: the least squared difference at any shift, over the larger of the two inks.
    spots = np.random.default_rng(1).random((3, 8, 9))
    of = np.stack([spots[0][6:8, 6:9], spots[1][:2, :3], spots[2][:2, 6:9], spots[0][:2, :3] / 2])
    want = [[min(((c[y:y + 2, x:x + 3] - a) ** 2).sum() for y in range(7) for x in range(7))
             / max((a ** 2).sum(), (c ** 2).sum()) for a in of] for c in spots]
    must(np.allclose(distances(spots, of[None]), want, rtol=0, atol=1e-12)
         and np.allclose(distances(spots, of[:3, None])[:, 0], np.diag(want), rtol=0, atol=1e-12)
         and np.allclose(distances(spots[:2], of[[[0, 1], [1, 2]]]),
                         [want[0][:2], want[1][1:3]], rtol=0, atol=1e-12),
         "case 'distances': two pictures' unlikeness is wrong")

    noise = np.random.default_rng(2).random((CH, 12 * CW)) * 60

    def shapes(line, *drawn, least=MARGIN):
        """What the shape rule says of a line whose cells are drawn as mixes of A, B and C."""
        ink = {k: np.zeros((CH, CW)) for k in "ABC"}
        ink["A"][6:26, 3:7] = ink["B"][6:26, 13:17] = ink["C"][14:18, 3:17] = 255
        sheet = noise[:, :len(line) * CW].copy()
        for c, mix in enumerate(drawn):
            sheet[:, c * CW:(c + 1) * CW] += sum(ink[k] * part for k, part in mix.items())
        found = list(shape_items({"1L": {"lines": [line], "sheet": sheet, "top": 0}}))
        return [item for by, item in found if by > least]
    a, b, c = {"A": 1}, {"B": 1}, {"C": 1}
    same(shapes("AAA", a, a, a), [], "shape: one kind alone")
    same(shapes("AAAABBB", a, a, a, a, b, b, b), [], "shape: each as its own kind")
    same(shapes("AAAABBB", a, a, a, b, b, b, b), [("1L", "row 1", 4, "shape", "A", "B")],
         "shape: a B under an A")
    # A smudged A: nearer a B by less than the margin, then by a little more.
    for part, want in ((0.51, []), (0.53, [("1L", "row 1", 4, "shape", "A", "B")])):
        smudged = {"A": 1 - part, "B": part}
        same(shapes("AAAABBB", a, a, a, smudged, b, b, b), want, "shape: the margin")
    # And nearer by 0.0495, which is within NEAR of the margin, then by 0.0487, which is not.
    for part, want in ((0.5183, [("1L", "row 1", 4, "shape", "A", "B")]), (0.518, [])):
        smudged = {"A": 1 - part, "B": part}
        same(shapes("AAAABBB", a, a, a, smudged, b, b, b, least=0), want, "shape: near")
    same([kind(ch) for ch in "I1L"], ["1", "1", "L"], "shape: I and 1 are one kind")
    same(shapes("AAAACC", a, a, a, c, c, c), [], "shape: a kind seen only twice")
    return shapes


def self_test_commands(must, drawn, lines):
    """The commands, with a drawn sheet for the scan and the files in a folder of their own."""
    import contextlib
    import io
    import tempfile
    held = dict(globals())
    put = globals().update

    def run(*argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = main(list(argv))
            except (ListingError, SystemExit) as e:
                code = str(e)
        return code, out.getvalue()

    def same(got, want, name):
        must(got == want, f"case '{name}': {got} is not {want}")

    same([p.relative_to(ROOT).as_posix() for p in (SCAN, FIXTURES)],
         ["source/Peter-Thesis.pdf", "tests/listing"], "the files' places")
    # Which page a half page's name stands for; 273 is a listing page, 262 is not.
    put(render=lambda index: index, sheets=lambda page: {"L": ("L", page), "R": ("R", page)})
    try:
        same([half_page(n) for n in ("273R", "265L")], [("R", 303), ("L", 295)], "half page")
        kept, asked = {}, []
        put(render=lambda index: asked.append(index) or index)
        same([half_page(n, kept) for n in ("273L", "273R", "265L")],
             [("L", 303), ("R", 303), ("L", 295)], "half page kept")
        same(asked, [303, 295], "half page drawn once")
        put(upright_sheet=lambda name: "upright " + name)
        same(half_page("261"), "upright 261", "half page: an upright page")
        for name in ("262L", "273", "x273R"):
            try:
                half_page(name)
                must(False, f"case 'half page': {name} passes")
            except ListingError as e:
                same(str(e), f"{name} is not half of a listing page", "half page")
    finally:
        put(held)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        scan = tmp / "source" / "scan.pdf"
        put(ROOT=tmp, SCAN=scan, FIXTURES=tmp)
        try:
            same(run("fixtures"),
                 (2, "no scan at source/scan.pdf: run python tools/fetch_scan.py\n"), "no scan")
            code, text = run()
            must(code == "2" and "error: say what to do: fixtures, picture, place or --self-test"
                 in text, "case 'no command': it does not say what to do")
            must(run("picture", "273R")[0] == "2", "case 'picture': no folder is asked for")
            scan.parent.mkdir()
            scan.write_text("")
            asked = []
            put(half_page=lambda name: asked.append(name) or drawn)
            # The pictures: every row in one of the four, with a row of overlap at each cut.
            saved = {}
            firsts = []
            put(save=lambda sheet, path, first=None:
                firsts.append(first) or saved.update({path: sheet}))
            tall = np.arange(10 * CH * CW).reshape(10 * CH, CW)
            put(half_page=lambda name: asked.append(name) or tall)
            same(run("picture", "9L", "--out", str(tmp)), (0, ""), "picture")
            must(list(saved) == [tmp / f"9L-{k}.png" for k in (1, 2, 3, 4)]
                 and all(np.array_equal(got, tall[a * 32:b * 32]) for got, (a, b) in
                         zip(saved.values(), ((0, 4), (2, 7), (5, 10), (8, 10)))),
                 "case 'picture': the four pictures do not cover the sheet")
            same(firsts, [None] * 4, "picture: a half page's rows are not numbered")
            firsts.clear()
            put(upright_sheet=lambda name, lines=False: asked.append((name, lines)) or tall)
            same(run("picture", "258", "--out", str(tmp)), (0, ""), "picture: an upright page")
            same(firsts, [1, 3, 6, 9], "picture: the number of each picture's first row")
            put(upright_sheet=held["upright_sheet"])
            put(save=held["save"])
            made = []

            class Image:
                LANCZOS = "smooth"

                @classmethod
                def new(cls, mode, size, fill):
                    made.append(("new", mode, size, fill))
                    return cls(np.zeros(size[::-1]))

                def paste(self, other, at):
                    made.append(("paste", other.a.shape, at))

                def __init__(self, a, size=None):
                    self.a, (self.height, self.width) = a, a.shape

                @classmethod
                def fromarray(cls, a):
                    return cls(a)

                def resize(self, size, how):
                    made.append((self.a.tolist(), str(self.a.dtype), size, how))
                    return self

                def save(self, path):
                    made.append(path)

            class ImageDraw:
                @staticmethod
                def Draw(page):
                    must(page.a.shape == (128, 120), "case 'save': the margin is drawn elsewhere")
                    return ImageDraw

                @staticmethod
                def text(at, words, fill, font_size):
                    made.append((at, words, fill, font_size))
            pil = sys.modules.get("PIL")
            sys.modules["PIL"] = type("PIL", (), {"Image": Image, "ImageDraw": ImageDraw})
            try:
                save(np.array([[0.0, 255, 55]]), "x.png")
                plain = list(made)
                made.clear()
                save(np.zeros((128, 20)), "y.png", 7)
            finally:
                if pil is None:
                    del sys.modules["PIL"]
                else:
                    sys.modules["PIL"] = pil
            same(plain, [([[255, 0, 200]], "uint8", (6, 2), "smooth"), "x.png"], "save")
            same(made[1:], [("new", "L", (120, 128), 200), ("paste", (128, 20), (100, 0)),
                            ((10, 16), "7", 0, 32), ((10, 80), "8", 0, 32), "y.png"],
                 "save: the rows' numbers")
            (tmp / "end.txt").write_text("A\nBX\n\n", encoding="utf-8")
            same(read_lines(tmp / "end.txt"), ["A", "BX"], "read lines")
            # A reading in, the same words in their columns out.
            put(half_page=lambda name: asked.append(name) or drawn)
            words = "\n".join(" ".join(x.split()) for x in lines if x)
            (tmp / "words.txt").write_text(words + "\n\n", encoding="utf-8")
            same(run("place", "8R", str(tmp / "words.txt")), (0, "\n".join(lines) + "\n"), "place")
            same(asked, ["9L", ("258", True), "8R"], "the half page asked for")
            # The fixtures: the real files' names, with a line of a name outside ASCII.
            half = "\n".join(lines) + "\n"
            (tmp / "273R.txt").write_text(half, encoding="utf-8")
            (tmp / "273R.reading.txt").write_text(half.replace("ANY", "AMY"), encoding="utf-8")
            entry = {"half": "273R", "card": "AAAA 11", "column": 17, "rule": "reading",
                     "master": "N", "other": "M", "by": "agent", "evidence": "é"}
            plants = [
                {"id": "P1", "note": "é", "rule": "ink", "find": "+1", "put": "+1XX",
                 "card": "BBBB 2"},
                {"id": "P2", "note": "b", "rule": "reading", "find": "ANY WORDS",
                 "put": "ANY WORLD", "card": "AAAA 11"},
                {"id": "P3", "note": "c", "rule": "sequence", "find": "AAAA  11", "put": "AAAA  17",
                 "card": "AAAA 17"}]
            good = ("P1 é: FAIL 273R BBBB 2 column 23 [ink] text 'X', scan 'blank'\n"
                    "P2 b: FAIL 273R AAAA 11 column 23 [reading] text 'L', reading ''\n"
                    "P3 c: FAIL 273R AAAA 17 column 1 [sequence] text '17', scan 'AAAA 11'\n")

            def fixtures(plants, settled=(entry,)):
                for name, what in (("plants", plants), ("ledger", {"settled": list(settled)})):
                    (tmp / f"{name}.json").write_text(json.dumps(what, ensure_ascii=False),
                                                      encoding="utf-8")
                return run("fixtures")
            clean = "273R as printed: clean\n"
            same(fixtures(plants), (0, clean + good + "fixtures passed\n"), "fixtures")
            asked.clear()
            fixtures(plants)
            same(asked, ["273R"], "fixtures: the half page")
            missed = [dict(plants[0], card="BBBB 1"), dict(plants[0], rule="form")]
            same(fixtures(missed), (1, clean + "P1 é: NOT FLAGGED\n" * 2 + "2 FAIL\n"),
                 "fixtures: a plant that is not caught")
            stray = [dict(entry, half=h) for h in ("1L", "2L")]
            same(fixtures([], (entry, *stray)),
                 (1, "FAIL ledger entry 1 (1L AAAA 11) settles nothing\n"
                     "FAIL ledger entry 2 (2L AAAA 11) settles nothing\n2 FAIL\n"),
                 "fixtures: a listing that is not clean")
            for find in ("no such words", "AAAA"):
                same(fixtures([dict(plants[0], find=find)])[0],
                     "plant P1 does not match one place", "fixtures: a plant with no one place")
        finally:
            put(held)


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
    for by in ("blind judge", "person"):
        must(run(grown, ledger={"settled": [dict(entry, by=by)]}) == [],
             f"case 'ledger-by': an entry by {by!r} was refused")
    for by in ("x", ["agent"], None):
        found = run(grown, ledger={"settled": [dict(entry, by=by)]})
        want = f"FAIL ledger entry 0 is by {by!r}, not one of agent, blind judge, person"
        must(len(found) == 2 and want in found,
             f"case 'ledger-by': an entry by {by!r} gave {found}")
    must(len(run(grown, ledger={"settled": [entry, entry]})) == 1,
         "case 'twice': one finding uses up two entries")
    # A character just under the margin needs no entry and may have one; just over, it needs one.
    def shaped(by, entries):
        kept = globals()["shape_items"]
        globals()["shape_items"] = lambda halves: [(by, ("1L", "BBBB 1", 7, "shape", "O", "U"))]
        try:
            return run(ledger={"settled": entries})
        finally:
            globals()["shape_items"] = kept
    worn = dict(entry, card="BBBB 1", column=7, rule="shape", master="O", other="U")
    for by, entries, want in (
            (0.05, [], []), (0.05, [worn], []), (0.0501, [worn], []),
            (0.0501, [], ["FAIL 1L BBBB 1 column 7 [shape] text 'O', scan 'U'"]),
            (0.05, [worn, worn], ["FAIL ledger entry 1 (1L BBBB 1) settles nothing"])):
        got = shaped(by, entries)
        must(got == want, f"case 'near': {by} with {len(entries)} entries gives {got}")
    # The reports, word for word, and which entry is used.
    other = dict(entry, card="AAAA 12", column=19)
    must(run(grown, ledger={"settled": [other, entry, entry]}) == [
        "FAIL ledger entry 0 (1L AAAA 12) settles nothing",
        "FAIL ledger entry 2 (1L BBBB 2) settles nothing"],
         "case 'entries': the wrong entry is used")
    must(run(grown, ledger={"settled": [dict(entry, evidence="")]}) == [
        "FAIL ledger entry 0 is malformed",
        "FAIL 1L BBBB 2 column 23 [ink] text 'X', scan 'blank'"], "case 'words': the reports")
    must(run(reading=[])[0] == "FAIL 1L - column 0 [reading] text '', reading "
         "'there is no second reading'", "case 'words': the report of no reading")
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
    for words, why in ((["AAAA 9"], "1 lines in the reading, 6 on the sheet"),
                       (["AAAA 9 TOOLONGAWORDFORTHIS"] + ["AAAA 1"] * 5,
                        "no place on the sheet for 'TOOLONGAWORDFORTHIS' of "
                        "'AAAA 9 TOOLONGAWORDFORTHIS'")):
        try:
            spread(words, core_ink(draw(left)))
            must(False, f"case 'spread': passes, not {why}")
        except ListingError as e:
            must(str(e) == why, f"case 'spread': {e}")
    # Faint letters, a speck between two words, a last word as long as the first, empty rows.
    ink = np.zeros((5, 20), int)
    ink[1, [0, 1, 2, 3, 5, 7, 8, 9, 15, 16, 17, 18]] = ink[3, [0, 1, 2, 3, 6]] = 18
    ink[1, 12] = 17
    must(spread(["AAAA 1", "", "AAAA 2"], np.delete(ink, [7, 8, 9], 1)) == ["AAAA 1", "", "AAAA  2"]
         and spread(["AAAA TOO LAST", "AAAA 2"], ink) == ["AAAA   TOO     LAST", "", "AAAA  2"],
         "case 'spread': words do not go to their own runs of ink")
    self_test_geometry(must)
    self_test_upright(must)
    self_test_rules(must)
    self_test_commands(must, draw(left), left)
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
