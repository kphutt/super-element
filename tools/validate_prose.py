"""
validate_prose.py - phase 2 of the validation system (SE-5): check a chapter's prose against
an independent second reading of the scan, and settle what they disagree on.

    python tools/validate_prose.py check FILE --section "Chapter II"   # exit 1 on any FAIL
    python tools/validate_prose.py check FILE --pages 11-33            # the same, by page
    python tools/validate_prose.py read --section "Chapter II"         # the RapidOCR reading
    python tools/validate_prose.py crops FILE --section ... OUTDIR      # crops for the judge
    python tools/validate_prose.py judge-merge RESULTS.json FILE --section ... --model M
    python tools/validate_prose.py settle FILE --section ...            # judge -> ledger
    python tools/validate_prose.py fixtures                             # the acceptance test
    python tools/validate_prose.py --self-test                          # needs no scan

`--reference` in place of FILE and --section uses the five hand-checked reference pages
(docs/design/thesis-digitization/ocr-ab/reference/) as the master, with the fixture files in
tests/prose/. The design is docs/design/thesis-digitization/validation.md.

How a chapter file is read. Each printed page starts with a marker on its own, exactly
`<!-- page 38 -->` (or `<!-- page xiv -->` in the front matter), in rising order. A page with no
printed number (the cover and the dividers, by `kind` in source/page-map.json) is marked by its
PDF index, `<!-- page idx 20 -->`, and checked like any other page; it holds only its heading.
Text before the first marker, a repeated page, a page out of the page map's order, a malformed
marker, a page the section has but the file lacks and a page the file has but the section lacks
all fail.

How a page is compared. Both texts are reduced to the characters they print with the rules of
tools/ocr_ab.py (LaTeX counts as its glyphs, whitespace never counts). Displayed equations
($$...$$) are left out: phase 3 reads them a second time on their own. Inline math, words and
punctuation all count. Tables and figures are left out of both sides too (mask_page()): a
table's caption line and pipe-table lines, and an image link, from the master; from the
reading, every word whose box lies wholly inside that crop's region on the page, pinned by
tools/measure.py's CROPS. A figure's caption stays prose on both sides. A table or figure whose
crop is unknown or on another page fails (`region`). A list of tables or figures in the front
matter (list_sections()) is prose: only its pipes and delimiter row are left out of the master,
and its leader dots out of the reading; a list table outside a `LIST OF TABLES` or `LIST OF
FIGURES` section, or anything else inside one, fails (`list`). The master is aligned with the RapidOCR reading by edit distance; a
hyphen that ends a reading line inside a word may be dropped for free, since the master joins
a broken word, unless the chapter's readings print the same two words hyphenated inside a line
(compounds()). Every run of disagreeing characters is widened to the whole words of the
reading around it, and each such window is one FAIL line, unless the ledger settles it:

    FAIL thesis/02-x.md p. 38 line 4 [prose changed] master "number of" vs second reading "numbet of"

Types: `changed` (both sides have text, it differs), `missing` (the reading has text the
master lacks), `extra` (the master has text the reading lacks), `line` (a reading line of
LINE_MIN or more characters is mostly missing from the master: a skipped line), `count` (the
page's character counts differ by more than COUNT_BAND, with each settled window counted as
the master has it), `kept` (a typo the ledger keeps on purpose is no longer in the master),
and `page`/`marker`/`reading`/`ledger`/`region`/`list` for the fail-closed structure checks.

The ledger (one JSON file per chapter) holds `settled` entries, each pinning the master text,
the reading's text and MASTER_CONTEXT characters of master context on each side, so a later
edit reopens it; and `kept` entries, each pinning a printed typo the master keeps, which must
stay. Only a settlement where the scan supports the master is valid: a disagreement the scan
decides against the master is a master error, fixed in the master, never filed.

The blind judge. `crops` cuts each open disagreement's words out of the 300 DPI page and names
the file by a hash of its page and box, so the file name says nothing about either reading. A
fresh vision context reads only those crops with docs/design/thesis-digitization/judge-prompt.md.
`settle` writes a ledger entry when the judge's reading equals the master's exactly, and lists
everything else (the judge siding with the second reading, or a three-way split) for a person.

`check`, `settle` and the self-test need only the standard library; `read` needs PyMuPDF and
RapidOCR, and `crops` PyMuPDF and Pillow (tools/requirements-ocr-ab.txt, wheels only).
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import re
import sys
import tempfile
import unicodedata
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "source" / "Peter-Thesis.pdf"
PAGE_MAP = ROOT / "source" / "page-map.json"
DESIGN = ROOT / "docs" / "design" / "thesis-digitization"
REFERENCE = DESIGN / "ocr-ab" / "reference"
JUDGE_PROMPT = DESIGN / "judge-prompt.md"
FIXTURES = ROOT / "tests" / "prose"
THESIS = ROOT / "thesis"
MEASURE = ROOT / "tools" / "measure.py"
REGION_FIXTURES = FIXTURES / "regions"

DPI = 300
MIN_SCORE = 0.5        # RapidOCR boxes below this confidence are dropped, as in tools/ocr_ab.py
LINE_MIN = 20          # a reading line this long must align (catches a skipped line)
LINE_MATCHED = 0.5     # ... "align" means at least this share of its characters match
COUNT_BAND = 0.10      # the page's prose character counts may differ by this share at most
SCRIPT_MAX = 3         # a line this short, on an equation, may be one of its scripts (below)
# Connecting words short enough to pass for a script; a longer one is past SCRIPT_MAX.
CONNECTING = {"and", "or", "for", "in", "of", "to", "is", "as", "by", "if", "on", "at", "so",
              "but", "nor", "ie", "eg"}
LIST_MARK = re.compile(r"\(\w\)")  # a list marker, "(1)" or "(a)"; no script here has brackets
MASTER_CONTEXT = 8     # master characters each side that a ledger entry pins
CROP_ZOOM = 2          # judge crops are the 300 DPI pixels, enlarged this many times
CROP_PAD = (0.3, 0.45)  # padding around a crop, in character widths and line heights

# A printed page number, a lower-case roman numeral, or for a page with no printed number (the
# cover and the dividers, by their `kind` in source/page-map.json) its PDF index: `idx 20`.
MARKER = re.compile(r"<!-- page ([1-9][0-9]*|[ivxlc]+|idx (?:0|[1-9][0-9]*)) -->")
# The kinds of page in the page map. A chapter file marks every page of its section, whatever
# its kind; a kind not listed here fails the coverage check (tools/validate.py) instead.
KINDS = {"numbered", "rotated_listing", "cover", "divider"}
COMMENT = re.compile(r"<!--.*?-->", re.S)
# A table's caption paragraph and its pipe-table lines (tools/validate_tables.py checks both),
# and an image link, whose alt text may hold one level of brackets ("Ref. [41]").
# A caption the typist wrote in mixed case (Chapter V's `Table 5.3  FORCES ...`) counts too,
# but only with the caption's two spaces after its number: a prose line that opens with
# "Table 4.3 contains ..." is prose, still compared.
TABLE_CAPTION = re.compile(r"(?m)^\*?((?:TABLE\s+|Table[ \t]+(?=(?:[0-9]+|[A-Z])\.[0-9]+[ \t]{2}))"
                           r"((?:[0-9]+|[A-Z])\.[0-9]+)\b[^\n]*?)\*?[ \t]*$")


# A table continued on another page prints a caption of its own there, `TABLE 4.6 (continued)`,
# over the rest of its rows. That part is checked as a table of its own, keyed `4.6 (continued)`,
# against its own crop table-4-6-continued; the lists of tables name only the first part.
CONTINUED = " (continued)"


def table_key(m):
    """The table a TABLE_CAPTION match names: its number, or `4.6 (continued)` when the whole
    caption is `TABLE 4.6 (continued)`."""
    rest = m.group(1)[m.end(2) - m.start(1):].strip()
    return m.group(2) + CONTINUED if rest == CONTINUED.strip() else m.group(2)


def table_crop(key):
    """The crop name for TABLE <key>: table-4-4, table-a-1 for an appendix's TABLE A.1, or
    table-4-6-continued for `4.6 (continued)`."""
    number = key.removesuffix(CONTINUED)
    return "table-" + number.lower().replace(".", "-") + ("-continued" if number != key else "")


def crop_key(name):
    """The table key a table crop name stands for: table_crop()'s inverse."""
    body = name.removeprefix("table-")
    number = body.removesuffix("-continued").replace("-", ".").upper()
    return number + (CONTINUED if body.endswith("-continued") else "")


PIPE_LINE = re.compile(r"(?m)^[ \t]*\|.*$")
IMAGE = re.compile(r"!\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(([^)\s]+)[^)]*\)")
# The front matter's lists of tables and figures (SE-32). A list section starts at a heading
# that is exactly `LIST OF TABLES` or `LIST OF FIGURES` and runs to the next heading or the next
# unnumbered page's marker. On each page it holds one pipe table, headed as printed
# (LIST_HEADER: NUMBER for tables, FIGURE for figures, then DESCRIPTION and PAGE), one row per entry: its number (3.1,
# A.1), its description and its page. The cells are prose, compared with the scan; the pipes and
# the delimiter row print nothing. No row starts with `TABLE`, so no caption rule sees it, and
# tools/validate.py checks each entry's number and page against the captions and page map.
LIST_HEADING = re.compile(r"(?m)^[ \t]*#{1,6}[ \t]+LIST OF (TABLES|FIGURES)[ \t]*$")
HEADING = re.compile(r"(?m)^[ \t]*#{1,6}[ \t]")
UNNUMBERED_MARKER = re.compile(r"<!-- page idx ")
LIST_NUMBER = re.compile(r"(?:[1-9][0-9]*|[A-Z])\.[1-9][0-9]*")
LIST_PAGE = re.compile(r"[1-9][0-9]*")
LIST_DELIMITER = re.compile(r":?-{3,}:?")
LEADER = re.compile(r"[.·]+")
LIST_KIND = {"TABLES": "TABLE", "FIGURES": "FIG."}
# Each list's header row, as the scan prints it (pp. viii, ix and x).
LIST_HEADER = {"TABLE": ["NUMBER", "DESCRIPTION", "PAGE"],
               "FIG.": ["FIGURE", "DESCRIPTION", "PAGE"]}

_spec = importlib.util.spec_from_file_location("ocr_ab", ROOT / "tools" / "ocr_ab.py")
ocr_ab = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ocr_ab)


class Fail(dict):
    """One mismatch: a dict with page, type, and what each side shows."""


# ----------------------------------------------------------------------------
# Page markers
# ----------------------------------------------------------------------------
OUT_OF_ORDER = "marker out of order"


def page_label(page):
    """A page map entry's label: its printed number, or `idx N` for a page with none."""
    return page["printed"] if page["printed"] else f"idx {page['index']}"


def unnumbered(label):
    return label.startswith("idx ")


def page_order(label):
    """Sort key for a printed page label: roman numerals before arabic ones. An unnumbered
    page has no place among the printed numbers; its order comes from the page map."""
    if unnumbered(label):
        return (2, int(label[4:]))
    if label.isdigit():
        return (1, int(label))
    vals = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}
    total = 0
    for a, b in zip(label, label[1:] + " "):
        total += -vals[a] if vals.get(b, 0) > vals[a] else vals[a]
    return (0, total)


def parse_pages(text):
    """Split a chapter file at its page markers.

    Returns ({label: (start, end)}, [Fail]): each page's text runs from the end of its marker
    to the next marker. Anything that looks like a page marker but is not exactly one fails.
    """
    fails, pages, order = [], {}, []
    for m in COMMENT.finditer(text):
        looks_like = re.match(r"<!--\s*page\b", m.group(0), re.I)
        if looks_like and not MARKER.fullmatch(m.group(0)):  # guard: marker-malformed
            fails.append(Fail(page="-", type="marker", line=_line(text, m.start()),
                              detail=f"malformed page marker {m.group(0)!r}"))
    if "<!--" in COMMENT.sub("", text):  # guard: comment-unclosed
        fails.append(Fail(page="-", type="marker", line=_line(text, text.index("<!--")),
                          detail="an HTML comment is never closed"))
    marks = list(MARKER.finditer(COMMENT.sub(lambda m: m.group(0) if MARKER.fullmatch(
        m.group(0)) else " " * len(m.group(0)), text)))
    if not marks:
        fails.append(Fail(page="-", type="marker", line=1, detail="no page markers at all"))
        return pages, fails
    head = text[:marks[0].start()]
    if ocr_glyphs(head):  # guard: before-marker
        fails.append(Fail(page="-", type="marker", line=1,
                          detail="text before the first page marker"))
    for k, m in enumerate(marks):
        label = m.group(1)
        end = marks[k + 1].start() if k + 1 < len(marks) else len(text)
        if label in pages:  # guard: page-duplicate
            fails.append(Fail(page=label, type="page", line=_line(text, m.start()),
                              detail="this page has a second marker"))
            continue
        # Printed numbers must rise. An unnumbered page is left out of this order (its place is
        # checked against the page map in check_text(), which knows the section).
        if order and page_order(label) <= page_order(order[-1]):  # guard: page-order
            fails.append(Fail(page=label, type="page", line=_line(text, m.start()),
                              detail=f"{OUT_OF_ORDER}, after p. {order[-1]}"))
        pages[label] = (m.end(), end)
        if not unnumbered(label):
            order.append(label)
    return pages, fails


def _line(text, offset):
    return text.count("\n", 0, offset) + 1


# ----------------------------------------------------------------------------
# Tables and figures: left out of both sides, by the crop's own box on the page
# ----------------------------------------------------------------------------
_REGIONS = {}


def crop_regions(path=MEASURE):
    """{"crops": {name: (pdf index, x0, y0, x1, y1)}, "models": {model id: crop name}}.

    Read from tools/measure.py's CROPS and SKETCHES literals, which pin each ground-truth crop
    to its page region at 300 DPI, so this check needs no NumPy. The models map lets an image
    link to a model's generated drawing find the crop its sketch sits in."""
    key = Path(path).resolve()
    if key not in _REGIONS:
        found = {}
        for node in ast.parse(Path(path).read_text(encoding="utf-8")).body:
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id in ("CROPS", "SKETCHES")):
                found[node.targets[0].id] = ast.literal_eval(node.value)
        _REGIONS[key] = {
            "crops": {n: (i, x, y, x + w, y + h) for n, (i, x, y, w, h) in found["CROPS"].items()},
            "models": {m: spec["crop"] for m, spec in found["SKETCHES"].items()}}
    return _REGIONS[key]


def region_name(target, regions):
    """The crop an image link shows: figures/<crop>.png, or a model's generated drawing in
    elements/ (its sketch's crop). None when the link names no crop."""
    p = PurePosixPath(target)
    if p.parent.name == "figures" and p.suffix == ".png":
        return p.stem
    m = re.fullmatch(r"(.+?)(\.preview\.png|\.svg)", p.name)
    if p.parent.name == "elements" and m:
        return regions["models"].get(m.group(1))
    return None


def _inside(box, region):
    return (region[1] <= box[0] and region[2] <= box[1] and box[2] <= region[3]
            and box[3] <= region[4])


def mask_page(page_text, reading, regions=None, lists=()):
    """(page text, reading, [problem]) with every table and figure left out of both sides.

    The master: a table's caption line and its pipe-table lines (tools/validate_tables.py
    checks both against the crop), and an image link (it prints nothing), blanked with offsets
    kept. The reading: every word whose box lies wholly inside the crop's region on the page,
    from tools/measure.py's CROPS, so a word of prose next to a table, even one RapidOCR set on
    the table's line, is still compared. A figure's caption is prose, since no other check
    reads it yet: in a figure's region, the reading line that starts "FIG" and every word below
    its top stay. A table or figure with no crop region, or whose crop is on another page,
    is a problem and nothing of it is left out, so the page fails rather than passes. So is an
    image link to a table's crop (a table is left out only by its caption and pipe table), and
    a table crop on this scan page that no TABLE caption with its pipe table here claims.
    lists: the (start, end) of each list table on this page, from list_sections().
    """
    images = list(IMAGE.finditer(page_text))
    regions = crop_regions() if regions is None else regions
    blank, problems, tables, figures = list(page_text), [], [], []

    def cut(a, b):
        blank[a:b] = [c if c == "\n" else " " for c in page_text[a:b]]

    def region(name, what):
        crop = regions["crops"].get(name) if name else None
        if crop is None:  # guard: region-missing
            problems.append((what, f"{what} has no crop region in tools/measure.py CROPS, so "
                                   "the prose check cannot leave it out of the reading"))
            return None
        if crop[0] != reading["pdf_index"]:  # guard: region-page
            problems.append((what, f"{what}: its crop {name} is on PDF page {crop[0]}, not this "
                                   f"page ({reading['pdf_index']})"))
            return None
        return crop
    # A list of tables or figures (list_sections()) is prose, not a table: only its pipes and
    # its delimiter row are left out, and its cells are compared like any other text.
    blocks = [[a, b] for a, b in pipe_blocks(page_text) if (a, b) not in lists]
    for a, b in lists:  # guard: list-prose
        for k, line in enumerate(re.finditer(r"[^\n]+", page_text[a:b])):
            if k == 1:
                cut(a + line.start(), a + line.end())
        for m in re.finditer(r"\|", page_text[a:b]):
            cut(a + m.start(), a + m.end())
    caps = list(TABLE_CAPTION.finditer(page_text))
    for a, b in blocks:
        # Its caption is the last one above it with no other table in between, as
        # tools/validate_tables.py's find_table() pairs them.
        prior = [c for c in caps if c.end() <= a
                 and not any(c.end() <= a2 < a for a2, _ in blocks)]
        cap = prior[-1] if prior else None
        if cap is None:  # guard: table-caption
            problems.append(("a pipe table", "a pipe table with no TABLE caption above it has "
                                             "no crop region, so the prose check cannot leave "
                                             "it out of the reading"))
            continue
        key = table_key(cap)
        crop = region(table_crop(key), f"TABLE {key}")
        if crop is None:
            continue
        cut(cap.start(), cap.end())  # guard: table-master
        cut(a, b)
        tables.append(crop)
    for m in images:
        if any(a <= m.start() < b for a, b in blocks):
            continue  # inside a pipe table: left out with it, or failed with it
        name = region_name(m.group(1), regions)
        if name and name.startswith("table-"):  # guard: image-table
            problems.append((m.group(1), f"image {m.group(1)!r} shows the table crop {name}: a "
                                         "table is left out only by its TABLE caption and pipe "
                                         "table, never by an image link"))
            continue
        crop = region(name, f"image {m.group(1)!r}")
        if crop is None:
            continue
        cut(m.start(), m.end())  # guard: image-master
        figures.append(crop)
    # Every table crop on this scan page must be claimed by its TABLE caption and pipe table
    # here, or a table dropped from the master would go unchecked: tools/validate_tables.py
    # runs only for a caption it finds.
    for name, crop in sorted(regions["crops"].items()):
        if (name.startswith("table-") and crop[0] == reading["pdf_index"]
                and crop not in tables):  # guard: table-unclaimed
            problems.append((name, f"the scan page holds the crop {name}, but no "
                                   f"TABLE {crop_key(name)} "
                                   "caption with its pipe table on this page claims it"))
    tops = []
    for crop in figures:
        heads = [min(sg["box"][1] for sg in line) for line in reading["lines"]
                 if line and line[0]["words"] and _inside(line[0]["words"][0][1], crop)
                 and line[0]["words"][0][0].upper().startswith("FIG")]
        tops.append((crop, min(heads) if heads else float("inf")))

    def drop(box):
        if any(_inside(box, crop) for crop in tables):  # guard: table-reading
            return True
        return any(_inside(box, crop) and (box[1] + box[3]) / 2 < top  # guard: figure-caption
                   for crop, top in tops)
    # A list's leader, the dots typed between an entry and its page number, is layout: the list
    # markup leaves it out, so on a page with a list it is left out of the reading too. Only
    # dots go: a word of nothing but dots, and the dots that end the word before a line's last
    # word when that word is a page number. Dots typed into the master still fail. The cost: a
    # period the scan prints at the end of a description, right before the page number (`etc.`,
    # `Ref.`), is dropped from the reading too, so a master that leaves it out is not caught.
    leaders = set()
    if lists:
        for li, line in enumerate(reading["lines"]):
            flat = [(si, wi, w[0]) for si, sg in enumerate(line) for wi, w in enumerate(sg["words"])]
            for k, (si, wi, word) in enumerate(flat):
                if LEADER.fullmatch(word):  # guard: list-leader
                    leaders.add((li, si, wi, ""))
                elif (k == len(flat) - 2 and LIST_PAGE.fullmatch(flat[-1][2])
                      and re.search(r"\w\.+$", word)):
                    leaders.add((li, si, wi, word.rstrip(".")))
    lines, changed = [], False
    for li, line in enumerate(reading["lines"]):
        segs = []
        for si, sg in enumerate(line):
            cut_to = {wi: new for l2, s2, wi, new in leaders if (l2, s2) == (li, si)}
            kept = [[cut_to[wi], w[1]] if wi in cut_to else w
                    for wi, w in enumerate(sg["words"]) if not drop(w[1])]
            kept = [w for w in kept if w[0]]
            if len(kept) == len(sg["words"]) and not cut_to:
                segs.append(sg)
                continue
            changed = True
            if kept:
                segs.append({**sg, "text": " ".join(w[0] for w in kept), "words": kept,
                             "box": [min(w[1][0] for w in kept), min(w[1][1] for w in kept),
                                     max(w[1][2] for w in kept), max(w[1][3] for w in kept)]})
        if segs:
            lines.append(segs)
    return "".join(blank), ({**reading, "lines": lines} if changed else reading), problems


# ----------------------------------------------------------------------------
# Lists of tables and figures (SE-32)
# ----------------------------------------------------------------------------
def pipe_blocks(text):
    """[[start, end]] of each run of pipe-table lines with only blank lines between them."""
    blocks = []
    for m in PIPE_LINE.finditer(text):
        if blocks and not text[blocks[-1][1]:m.start()].strip():
            blocks[-1][1] = m.end()
        else:
            blocks.append([m.start(), m.end()])
    return blocks


def _cells(line):
    """The cells of one pipe-table line, or None when it is not `| a | b | c |`."""
    line = line.strip()
    if len(line) < 2 or not (line.startswith("|") and line.endswith("|")):
        return None
    return [c.strip() for c in line[1:-1].split("|")]


def _list_shaped(header):
    return header is not None and len(header) == 3 and header[0] != "" and header[1:] == [
        "DESCRIPTION", "PAGE"]


def list_sections(text):
    """The lists of tables and figures in a chapter file: (entries, spans, [Fail]).

    entries: [{"kind": "TABLE" or "FIG.", "number", "page", "where", "line"}], one per row;
    where is the page marker's label. spans: [(start, end)] of each list table, which the table
    rules leave alone and the prose check reads as prose. Fails closed: a list-shaped table
    outside a list section, any other text or table inside one, a malformed row and a number
    listed twice each fail (type `list`).
    """
    fails, entries, spans = [], [], []
    marked = COMMENT.sub(lambda m: m.group(0) if MARKER.fullmatch(m.group(0))
                         else " " * len(m.group(0)), text)

    def fail(offset, detail):
        fails.append(Fail(page=_page_at(text, offset), type="list", line=_line(text, offset),
                          detail=detail))
    sections = []
    for m in LIST_HEADING.finditer(text):
        ends = [h.start() for h in HEADING.finditer(text, m.end())][:1]
        ends += [u.start() for u in UNNUMBERED_MARKER.finditer(marked, m.end())][:1]
        sections.append((m.end(), min(ends + [len(text)]), LIST_KIND[m.group(1)]))
    blocks = pipe_blocks(text)
    for a, b in blocks:
        lines = [x for x in text[a:b].splitlines() if x.strip()]
        rows = [_cells(x) for x in lines]
        home = [s for s in sections if s[0] <= a and b <= s[1]]
        if not home:
            if rows and _list_shaped(rows[0]):  # guard: list-outside
                fail(a, "a list table (… | DESCRIPTION | PAGE) outside a LIST OF TABLES or "
                        "LIST OF FIGURES section")
            continue
        kind = home[0][2]
        if rows[0] != LIST_HEADER[kind]:  # guard: list-header
            want = " | ".join(LIST_HEADER[kind])
            fail(a, f"a pipe table in a {'figure' if kind == 'FIG.' else 'table'} list must be "
                    f"headed as printed, | {want} |, not {lines[0].strip()!r}")
            continue
        spans.append((a, b))
        if len(rows) < 2 or rows[1] is None or len(rows[1]) != 3 or not all(
                LIST_DELIMITER.fullmatch(c) for c in rows[1]):  # guard: list-delimiter
            fail(a, "a list table's second line must be its delimiter row |---|---|---|")
        nonblank = [(a + lm.start(), lm.group(0)) for lm in re.finditer(r"[^\n]+", text[a:b])
                    if lm.group(0).strip()]
        for at, raw in nonblank[2:]:
            row = _cells(raw)
            if (row is None or len(row) != 3 or not LIST_NUMBER.fullmatch(row[0]) or not row[1]
                    or not LIST_PAGE.fullmatch(row[2])):  # guard: list-row
                fail(at, f"a list row must be | number (3.1, A.1) | description | page |, not "
                         f"{raw.strip()!r}")
                continue
            entries.append({"kind": kind, "number": row[0], "page": row[2],
                            "where": _page_at(text, at), "line": _line(text, at)})
    for s0, s1, kind in sections:
        rest = list(marked[s0:s1])
        for a, b in spans + [(m.start(), m.end()) for m in MARKER.finditer(marked)]:
            lo, hi = max(a, s0), min(b, s1)
            if lo < hi:
                rest[lo - s0:hi - s0] = " " * (hi - lo)
        stray = re.search(r"\S", "".join(rest))
        if stray:  # guard: list-stray
            fail(s0 + stray.start(), "text in a list section outside its list table: every "
                                     "entry is a row of the table")
    seen = set()
    for e in entries:
        key = (e["kind"], e["number"])
        if key in seen:  # guard: list-twice
            fails.append(Fail(page=e["where"], type="list", line=e["line"],
                              detail=f"{e['kind']} {e['number']} is listed twice"))
        seen.add(key)
    return entries, spans, fails


def _page_at(text, offset):
    """The label of the last page marker before offset, or '-'."""
    label = "-"
    for m in MARKER.finditer(text, 0, offset):
        label = m.group(1)
    return label


# ----------------------------------------------------------------------------
# Glyphs: the characters each text prints, with where they came from
# ----------------------------------------------------------------------------
def _norm(chunk):
    """The normalisation of tools/ocr_ab.py glyphs(): NFKC, the minus sign, then NFD."""
    chunk = unicodedata.normalize("NFKC", chunk).replace("−", "-")
    return [c for c in unicodedata.normalize("NFD", chunk) if not c.isspace()]


def ocr_glyphs(text):
    """Glyph characters of a Markdown fragment, the way tools/ocr_ab.py counts them."""
    return [g[0] for g in master_glyphs(text)]


def master_glyphs(text, names=None):
    """[(char, kind, start, end)] for a Markdown master, with source offsets.

    The same characters and kinds as tools/ocr_ab.py glyphs() (the self-test holds it to
    that), plus HTML comments dropped. kind is word, punct, inline or display. names:
    {LaTeX command: glyph}, such as {"sigma": "σ"}, printed as that glyph inside a formula
    instead of as the command's letters; tools/validate_equations.py passes its Greek
    letters, so that a formula is found by the letter RapidOCR reads.
    """
    blank = list(text)
    pats = (COMMENT, re.compile(r"(?m)^[ \t]*#+[ \t]*"), re.compile(r"(?m)^[ \t]*>[ \t]?"))
    for pat in pats:
        for m in pat.finditer(text):
            blank[m.start():m.end()] = " " * (m.end() - m.start())
    s = "".join(blank)
    out = []
    for m in re.finditer(r"\$\$(.+?)\$\$|\$(.+?)\$|([^$]+)", s, re.S):
        display, inline, prose = m.groups()
        if prose is None:
            kind = "display" if display is not None else "inline"
            tex = display if display is not None else inline
            if names:
                tex = re.sub(r"\\([A-Za-z]+)",  # guard: names
                             lambda n: names.get(n.group(1), n.group(0)), tex)
            for c in _norm(ocr_ab.latex_glyphs(tex)):
                out.append((c, kind, m.start(), m.end()))
            continue
        i, base = 0, m.start(3)
        while i < len(prose):
            if prose.startswith("**", i):
                i += 2
                continue
            if prose[i] != "\\":
                for c in _norm(prose[i]):
                    out.append((c, "word" if c.isalnum() else "punct", base + i, base + i + 1))
            i += 1
    return out


def compounds(readings):
    """The pairs of words that readings print with a hyphen inside a line: {("large", "panel")}.

    A hyphen inside a line is printed on purpose, so the same pair broken at a line end is a
    compound that keeps its hyphen, and not one word that was broken to fit.
    """
    out = set()
    for reading in readings.values():
        for line in reading["lines"]:
            for word in (w for seg in line for w, _box in seg["words"]):
                parts = re.findall(r"[^\W_]+(?:-[^\W_]+)+", word.lower())
                for part in parts:
                    halves = part.split("-")
                    out |= set(zip(halves, halves[1:]))
    return out


def reading_glyphs(reading, known=frozenset()):
    """[(char, line, word, soft)] for a RapidOCR reading. soft marks a line-end hyphen that
    may be dropped: not one inside a compound of known, from compounds()."""
    out = []
    lines = reading["lines"]
    for li, line in enumerate(lines):
        words = [w for seg in line for w in seg["words"]]
        for wi, (text, _box) in enumerate(words):
            gl = _norm(text)
            for k, c in enumerate(gl):
                soft = (c == "-" and k == len(gl) - 1 and wi == len(words) - 1
                        and len(gl) > 1 and _next_starts_lower(lines, li)
                        and _halves(text, lines, li) not in known)  # guard: compound
                out.append((c, li, (li, wi), soft))
    return out


def _next_starts_lower(lines, li):
    for line in lines[li + 1:li + 2]:
        for seg in line:
            for text, _ in seg["words"]:
                return text[:1].islower()
    return False


def _halves(text, lines, li):
    """The last word of text, which ends line li with a hyphen, and the first of the next line."""
    first = next(w for seg in lines[li + 1] for w, _box in seg["words"])
    return (re.search(r"[^\W_]*(?=\W*$)", text.lower())[0],
            re.match(r"[^\W_]*", first.lower())[0])


# ----------------------------------------------------------------------------
# Alignment
# ----------------------------------------------------------------------------
def align(master, reading):
    """Edit-distance alignment of two glyph lists, master [(c, ...)] and reading [(c, ..., soft)].

    A soft reading hyphen left unmatched costs nothing. Returns ops (op, i, j): op is "=",
    "sub", "del" (a master glyph with no reading glyph) or "ins" (a reading glyph with no
    master glyph); i and j are indices, or None.
    """
    n, m = len(master), len(reading)
    mc = [g[0] for g in master]
    rc = [g[0] for g in reading]
    ic = [0 if g[3] else 1 for g in reading]
    prev = [0] * (m + 1)
    for j in range(1, m + 1):
        prev[j] = prev[j - 1] + ic[j - 1]
    rows = [prev]
    for i in range(1, n + 1):
        cur = [i] + [0] * m
        c = mc[i - 1]
        for j in range(1, m + 1):
            a = prev[j - 1] + (c != rc[j - 1])
            b = prev[j] + 1
            d = cur[j - 1] + ic[j - 1]
            cur[j] = a if a <= b and a <= d else (b if b <= d else d)
        rows.append(cur)
        prev = cur
    ops, i, j = [], n, m
    while i or j:
        if i and j and rows[i][j] == rows[i - 1][j - 1] + (mc[i - 1] != rc[j - 1]):
            ops.append(("=" if mc[i - 1] == rc[j - 1] else "sub", i - 1, j - 1))
            i, j = i - 1, j - 1
        elif i and rows[i][j] == rows[i - 1][j] + 1:
            ops.append(("del", i - 1, None))
            i -= 1
        else:
            ops.append(("ins", None, j - 1))
            j -= 1
    return ops[::-1]


def soft_equal(a, b_lines):
    """True when glyph string a equals the lines b_lines read together, where a hyphen that
    ends a line inside a word may or may not be there."""
    pieces = ["".join(ocr_glyphs(x)) for x in b_lines]
    variants = {""}
    for k, p in enumerate(pieces):
        nxt = pieces[k + 1] if k + 1 < len(pieces) else ""
        opts = {p}
        if k + 1 < len(pieces) and len(p) > 1 and p.endswith("-") and nxt[:1].islower():
            opts.add(p[:-1])
        variants = {v + o for v in variants for o in opts}
    return a in variants


# ----------------------------------------------------------------------------
# Comparing one page
# ----------------------------------------------------------------------------
def compare_page(page_text, offset, reading, known):
    """Every disagreement window on one page, before the ledger.

    Returns (windows, counts). Each window is a dict with type, master and reading glyph
    strings, master context, master source range, and the reading words it covers.
    """
    mg, rg, ops, display_line = page_alignment(page_text, offset, reading, known=known)

    def kind(k, op, i, j):
        if i is not None:
            return "display" if mg[i][1] == "display" else "prose"
        return "display" if rg[j][1] in display_line else "prose"

    # Runs of disagreeing ops, never mixing displayed maths and prose.
    runs, cur = [], None
    for k, (op, i, j) in enumerate(ops):
        bad = op in ("sub", "del") or (op == "ins" and not rg[j][3])
        kd = kind(k, op, i, j) if bad else None
        if bad and kd == "prose":
            if cur and cur[1] == k - 1:
                cur[1] = k
            else:
                cur = [k, k]
                runs.append(cur)
        else:
            cur = None
    # Widen each run to whole reading words and whole master words (an inline formula is one
    # word), repeating until neither grows, then merge windows that touch.
    def bounds(key):
        out = {}
        for k, op in enumerate(ops):
            t = key(op)
            if t is not None:
                lo, hi = out.get(t, (k, k))
                out[t] = (min(lo, k), max(hi, k))
        return out
    tokens = master_tokens(page_text)
    word_ops = bounds(lambda op: rg[op[2]][2] if op[2] is not None else None)
    tok_ops = bounds(lambda op: tokens[op[1]] if op[1] is not None else None)
    spans = []
    for a, b in runs:
        lo, hi = a, b
        if not any(ops[k][2] is not None for k in range(a, b + 1)):
            # No reading text in the run: take the reading words on each side.
            lo = next((k for k in range(a - 1, -1, -1) if ops[k][2] is not None), a)
            hi = next((k for k in range(b + 1, len(ops)) if ops[k][2] is not None), b)
        while True:
            sel = ops[lo:hi + 1]
            spans_of = ([word_ops[rg[j][2]] for _, _, j in sel if j is not None]
                        + [tok_ops[tokens[i]] for _, i, _ in sel if i is not None])
            nlo = min([lo] + [x for x, _ in spans_of])
            nhi = max([hi] + [y for _, y in spans_of])
            if (nlo, nhi) == (lo, hi):
                break
            lo, hi = nlo, nhi
        if spans and lo <= spans[-1][1] + 1:
            spans[-1][1] = max(spans[-1][1], hi)
        else:
            spans.append([lo, hi])
    reading_lines = {}
    for c, li, w, soft in rg:
        reading_lines[li] = reading_lines.get(li, 0) + 1
    matched = {}
    for op, i, j in ops:
        if j is not None and op == "=":
            matched[rg[j][1]] = matched.get(rg[j][1], 0) + 1
    windows = []
    for lo, hi in spans:
        sel = ops[lo:hi + 1]
        mi = [i for _, i, _ in sel if i is not None]
        rj = [j for _, _, j in sel if j is not None]
        master = "".join(mg[i][0] for i in mi)
        reading_s = "".join(rg[j][0] for j in rj)
        first = mi[0] if mi else _master_at(ops, lo)
        last = mi[-1] if mi else first - 1
        before = "".join(g[0] for g in mg[max(0, first - MASTER_CONTEXT):first])
        after = "".join(g[0] for g in mg[last + 1:last + 1 + MASTER_CONTEXT])
        if mi:
            src = (mg[mi[0]][2], mg[mi[-1]][3])
        else:
            at = mg[first][2] if first < len(mg) else (mg[-1][3] if mg else offset)
            src = (at, at)
        words = []
        for j in rj:
            if not words or words[-1] != rg[j][2]:
                words.append(rg[j][2])
        lines = sorted({w[0] for w in words})
        skipped = [li for li in lines if reading_lines[li] >= LINE_MIN
                   and matched.get(li, 0) < LINE_MATCHED * reading_lines[li]
                   and li not in display_line]
        if skipped:  # guard: line
            typ = "line"
        else:
            bad = {op for op, i, j in sel
                   if op in ("sub", "del") or (op == "ins" and not rg[j][3])}
            typ = {frozenset({"del"}): "extra", frozenset({"ins"}): "missing"}.get(
                frozenset(bad), "changed")
        windows.append({"type": typ, "master": master, "reading": reading_s,
                        "before": before, "after": after, "src": src, "words": words})
    prose_master = sum(1 for g in mg if g[1] != "display")
    prose_reading = sum(1 for g in rg if g[1] not in display_line)
    return windows, (prose_master, prose_reading)


def page_alignment(page_text, offset, reading, names=None, known=frozenset()):
    """(master glyphs, reading glyphs, ops, display lines) for one page.

    A reading line is a display line when most of its glyphs align with displayed maths, or
    when absorb_scripts() takes it as one of an equation's scripts. tools/validate_equations.py
    uses the same alignment to find where each formula is on the page, with names, its
    Greek letters (master_glyphs). known is for reading_glyphs().
    """
    mg = [(c, k, a + offset, b + offset) for c, k, a, b in master_glyphs(page_text, names)]
    rg = reading_glyphs(reading, known)
    ops = align(mg, rg)
    on_display = {}
    for op, i, j in ops:
        if j is not None:
            li = rg[j][1]
            tot, disp = on_display.get(li, (0, 0))
            on_display[li] = (tot + 1, disp + (i is not None and mg[i][1] == "display"))
    display_line = {li for li, (tot, disp) in on_display.items() if disp * 2 > tot}
    absorb_scripts(reading, rg, display_line)
    return mg, rg, ops, display_line


def is_list_mark(line):
    """True when a reading line prints only a list marker, "(1)" or "( a )"."""
    return bool(LIST_MARK.fullmatch("".join(sg["text"] for sg in line).replace(" ", "")))


def absorb_scripts(reading, rg, display_line):
    """Add to display_line each reading line that is a script of a displayed equation.

    RapidOCR sometimes sets a superscript or subscript (the 1 of a raised -1) on a line of its
    own. Such a line belongs to the equation, not the prose, but only when all of these hold,
    so a dropped prose line or connecting word next to an equation is still checked:
    at most SCRIPT_MAX characters, not a connecting word, not a list marker, within the
    horizontal span of an equation line, and within half a line height of it. Only lines that
    align with displayed maths count as equation lines here, so an absorbed line never pulls
    in another. A list marker is also taken out of display_line: the end of a tag, "(2.1)",
    can align with a "(1)" the master dropped.
    """
    boxes = [(min(sg["box"][0] for sg in line), min(sg["box"][1] for sg in line),
              max(sg["box"][2] for sg in line), max(sg["box"][3] for sg in line))
             for line in reading["lines"]]
    if not boxes:
        return
    half = sorted(b[3] - b[1] for b in boxes)[len(boxes) // 2] / 2
    size = {}
    for c, li, w, soft in rg:
        size[li] = size.get(li, 0) + 1
    marker = {li for li, line in enumerate(reading["lines"]) if is_list_mark(line)}
    display_line -= marker  # guard: script-tag
    core = set(display_line)
    for li, (x0, y0, x1, y1) in enumerate(boxes):
        if li in core or li in marker:  # guard: script-marker
            continue
        if size.get(li, 0) > SCRIPT_MAX:  # guard: script-short
            continue
        letters = re.sub(r"[^a-z]", "", " ".join(sg["text"] for sg in reading["lines"][li]).lower())
        if letters in CONNECTING:  # guard: script-word
            continue
        for d in sorted(display_line):
            if d not in core:  # guard: script-no-cascade
                continue
            dx0, dy0, dx1, dy1 = boxes[d]
            if not (y0 - half < dy1 and dy0 < y1 + half):
                continue
            if x0 < dx0 or x1 > dx1:  # guard: script-inside
                continue
            display_line.add(li)
            break


def master_tokens(text):
    """For each master glyph, the word it belongs to: a run of non-space source text, or a
    whole $...$ formula."""
    out = []
    for c, kind, a, b in master_glyphs(text):
        if kind in ("inline", "display"):
            out.append(("math", a))
        else:
            lo = a
            while lo > 0 and not text[lo - 1].isspace():
                lo -= 1
            out.append(("word", lo))
    return out


def _master_at(ops, k):
    """Index of the first master glyph at or after op k (for a window with no master side)."""
    for op, i, j in ops[k:]:
        if i is not None:
            return i
    for op, i, j in reversed(ops[:k]):
        if i is not None:
            return i + 1
    return 0


# ----------------------------------------------------------------------------
# The ledger
# ----------------------------------------------------------------------------
SETTLED_KEYS = {"page", "master", "reading", "before", "after", "scan", "by", "evidence",
                "reason"}
KEPT_KEYS = {"page", "before", "master", "after", "reason"}
# Who settled a disagreement: the blind judge reading the crop exactly as the master has it; a
# person; or an agent that read the crops after the judge split, which is not a person.
SETTLERS = {"blind judge", "person", "agent"}


def load_ledger(path):
    """(ledger, [Fail]). A missing file is an empty ledger; a malformed one fails closed."""
    if not path.exists():
        return {"settled": [], "kept": []}, []
    fails = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as err:
        return {"settled": [], "kept": []}, [Fail(page="-", type="ledger", detail=str(err))]
    for n, e in enumerate(data.get("settled", [])):
        if set(e) != SETTLED_KEYS or e.get("scan") != "master":  # guard: ledger-invalid
            fails.append(Fail(page=e.get("page", "-"), type="ledger",
                              detail=f"settled entry {n} is malformed or does not side with "
                                     "the master (fix the master instead)"))
        elif not isinstance(e["by"], str) or e["by"] not in SETTLERS:  # guard: ledger-by
            fails.append(Fail(page=e.get("page", "-"), type="ledger",
                              detail=f"settled entry {n} is by {e['by']!r}, not one of "
                                     f"{', '.join(sorted(SETTLERS))}"))
    for n, e in enumerate(data.get("kept", [])):
        if set(e) != KEPT_KEYS or not e.get("master"):  # guard: kept-invalid
            fails.append(Fail(page=e.get("page", "-"), type="ledger",
                              detail=f"kept entry {n} is malformed"))
    if set(data) - {"about", "settled", "kept"}:
        fails.append(Fail(page="-", type="ledger", detail="unknown top-level keys"))
    data.setdefault("settled", [])
    data.setdefault("kept", [])
    return data, fails


def pin(page, w):
    return (page, w["master"], w["reading"], w["before"], w["after"])


# ----------------------------------------------------------------------------
# The whole check
# ----------------------------------------------------------------------------
_PAGE_CACHE = {}


def unread(entry, crop, judge):
    """Why an entry an agent settled cannot stand, or None: the blind judge has to have read its
    crop first. crop None: no crop can be cut for it, so there is nothing to read. judge: the
    judge file's data; None leaves the rule out, for a caller that only wants the comparison."""
    if (judge is not None and entry["by"] == "agent" and crop
            and crop not in judge["readings"]):  # guard: judge-first
        return f"settled by an agent, but the judge has not read its crop {crop}"
    return None


def check_text(text, expected, readings, ledger, regions=None, judge=None):
    """Check one master text. Returns a result dict: fails, open windows, settled, notes.

    regions: crop_regions(), where each table and figure sits on its page; None reads them
    from tools/measure.py when a page has a table or an image link.
    judge: load_judge(), for unread()."""
    fails, notes = [], []
    pages, f = parse_pages(text)
    fails += f
    _, list_spans, f = list_sections(text)
    fails += f
    for label in expected:
        if label not in pages:  # guard: page-missing
            fails.append(Fail(page=label, type="page", line=1,
                              detail="the section has this page; the file has no marker for it"))
    for label in pages:
        if label not in expected:  # guard: page-extra
            fails.append(Fail(page=label, type="page", line=1,
                              detail="a marker for a page outside this section"))
    # The marked pages must come in the section's order, the page map's, which is the only
    # order an unnumbered page has. A printed page parse_pages() already found out of order is
    # not reported again (SE-36).
    reported = {x["page"] for x in fails if x["detail"].startswith(OUT_OF_ORDER)}
    seen = [label for label in pages if label in expected]
    for prev, label in zip(seen, seen[1:]):
        if label in reported:  # guard: swap-once
            continue
        if expected.index(label) < expected.index(prev):  # guard: page-map-order
            fails.append(Fail(page=label, type="page", line=_line(text, pages[label][0]),
                              detail=f"marker out of the page map's order, after p. {prev}"))
    pins = {}
    for e in ledger["settled"]:
        pins.setdefault((e["page"], e["master"], e["reading"], e["before"], e["after"]), e)
    used = set()
    windows = []
    known = frozenset(compounds(readings))
    for label, (a, b) in pages.items():
        reading = readings.get(label)
        if reading is None:  # guard: no-reading
            fails.append(Fail(page=label, type="reading", line=_line(text, a),
                              detail="no second reading for this page"))
            continue
        lists = tuple((s0 - a, s1 - a) for s0, s1 in list_spans if a <= s0 and s1 <= b)
        page_text, reading, problems = mask_page(text[a:b], reading, regions, lists)
        for what, detail in problems:
            fails.append(Fail(page=label, type="region", line=_line(text, a), detail=detail))
        key = (page_text, json.dumps(reading, sort_keys=True), known)
        if key not in _PAGE_CACHE:
            ws, counts = compare_page(page_text, 0, reading, known)
            _PAGE_CACHE[key] = (ws, counts)
        ws, counts = _PAGE_CACHE[key]
        shift = 0
        for w in ws:
            w = {**w, "page": label, "src": (w["src"][0] + a, w["src"][1] + a),
                 "reading_obj": reading}
            w["line"] = _line(text, w["src"][0])
            w["master_src"] = " ".join(text[w["src"][0]:w["src"][1]].split())
            w["reading_src"] = _words_text(reading, w["words"])
            p = pin(label, w)
            if p in pins:  # guard: settled
                used.add(p)
                w["settled"] = pins[p]
                shift += len(w["reading"]) - len(w["master"])
                why = unread(pins[p], crop_id(w), judge)
                if why:
                    fails.append(Fail(page=label, type="ledger", line=w["line"],
                                      detail=f"master {w['master_src']!r}: {why}"))
            windows.append(w)
        # The counts, with each settled window read as the master has it: the ledger says the
        # scan supports the master there, so a settled speck does not count as printed text.
        pm, pr = counts
        pr -= shift  # guard: count-settled
        if pr and abs(pm - pr) > COUNT_BAND * pr:  # guard: count
            fails.append(Fail(page=label, type="count", line=_line(text, a),
                              detail=f"{pm} prose characters in the master, {pr} in the reading"))
        page_glyphs = "".join(g[0] for g in master_glyphs(page_text))
        for e in ledger["kept"]:
            pinned = e["before"] + e["master"] + e["after"]
            if e["page"] == label and pinned not in page_glyphs:  # guard: kept
                fails.append(Fail(page=label, type="kept", line=_line(text, a),
                                  master="", reading=e["master"],
                                  detail=f"the kept typo {e['master']!r} is no longer in the "
                                         f"master ({e['reason']})"))
    for e in ledger["settled"]:
        p = (e["page"], e["master"], e["reading"], e["before"], e["after"])
        if p not in used:
            notes.append(f"stale ledger entry p. {e['page']}: master {e['master']!r} vs "
                         f"reading {e['reading']!r} matches no disagreement")
    for w in windows:
        if "settled" not in w:
            fails.append(Fail(page=w["page"], type=w["type"], line=w["line"],
                              master=w["master_src"], reading=w["reading_src"], window=w))
    return {"fails": fails, "windows": windows, "notes": notes, "pages": pages}


def _words_text(reading, words):
    out, last_line = [], None
    for li, wi in words:
        flat = [w for seg in reading["lines"][li] for w in seg["words"]]
        if last_line is not None and li != last_line:
            out.append("/")
        out.append(flat[wi][0])
        last_line = li
    return " ".join(out)


def format_fail(label, f):
    if f["type"] in ("marker", "page", "reading", "count", "ledger", "region", "list"):
        return f"FAIL {label} p. {f['page']} line {f.get('line', '-')} [{f['type']}] {f['detail']}"
    if f["type"] == "kept":
        return (f"FAIL {label} p. {f['page']} [prose kept] master no longer has "
                f"{f['reading']!r}: {f['detail']}")
    return (f"FAIL {label} p. {f['page']} line {f['line']} [prose {f['type']}] "
            f"master \"{f['master']}\" vs second reading \"{f['reading']}\"")


def report(label, result, verbose=False):
    for f in result["fails"]:
        print(format_fail(label, f))
    for n in result["notes"]:
        print(f"NOTE {n}")
    if verbose:
        for w in result["windows"]:
            if "settled" in w:
                s = w["settled"]
                print(f"ok   {label} p. {w['page']} line {w['line']} master \"{w['master_src']}\" "
                      f"vs second reading \"{w['reading_src']}\": settled by {s['by']}")
    settled = sum(1 for w in result["windows"] if "settled" in w)
    print(f"{label}: {len(result['pages'])} pages, {len(result['windows'])} disagreements, "
          f"{settled} settled in the ledger, {len(result['fails'])} FAIL")
    return 1 if result["fails"] else 0  # guard: exit


# ----------------------------------------------------------------------------
# Inputs: masters, page sets, readings
# ----------------------------------------------------------------------------
def page_map():
    return json.loads(PAGE_MAP.read_text(encoding="utf-8"))


def section_pages(name):
    """Every page of a section, in page map order: printed numbers, and `idx N` for the
    cover and dividers, which a chapter file marks too."""
    pages = [p for p in page_map()["pages"] if p["section"] == name]
    if not pages:
        sys.exit(f"error: no pages in a section named {name!r}")
    return [page_label(p) for p in pages]


def parse_page_list(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += [str(k) for k in range(int(a), int(b) + 1)]
        else:
            out.append(part.strip())
    return out


def stem(label):
    if unnumbered(label):
        return f"idx{int(label[4:]):03d}"
    return f"p{int(label):03d}" if label.isdigit() else f"p{label}"


def load_readings(folder, labels):
    out = {}
    for label in labels:
        p = folder / f"{stem(label)}.json"
        if p.exists():
            out[label] = json.loads(p.read_text(encoding="utf-8"))
    return out


REFERENCE_PAGES = ["2", "8", "10", "28", "38"]


def reference_master(folder=REFERENCE, labels=REFERENCE_PAGES):
    """The five reference pages as one chapter file, each after its page marker."""
    return "".join(f"<!-- page {p} -->\n\n"
                   + (folder / f"{stem(p)}.md").read_text(encoding="utf-8").rstrip("\n")
                   + "\n\n" for p in labels)


# Two real pages that hold a table or a figure (SE-30): printed p. 68 (FIG. 3.4) and p. 97
# (TABLE 4.4), each transcribed as printed, with their RapidOCR readings, judge readings,
# ledger and planted errors in tests/prose/regions/.
REGION_PAGES = ["68", "97"]


def region_master():
    return reference_master(REGION_FIXTURES, REGION_PAGES)


# The real list of tables (SE-32): printed pp. viii and ix, transcribed as printed in the list
# markup (list_sections()), with their RapidOCR readings, judge readings, ledger and planted
# errors in tests/prose/lists/.
LIST_FIXTURES = FIXTURES / "lists"
LIST_PAGES = ["viii", "ix"]


def list_master():
    return reference_master(LIST_FIXTURES, LIST_PAGES)


def resolve(args):
    """(label, text, expected pages, readings dir, ledger path, judge path) for a command."""
    if args.reference:
        return ("reference pages", reference_master(), REFERENCE_PAGES, FIXTURES / "rapidocr",
                FIXTURES / "ledger.json", FIXTURES / "judge.json")
    if not args.file:
        sys.exit("error: name a chapter file, or use --reference")
    path = Path(args.file).resolve()
    if args.pages:
        expected = parse_page_list(args.pages)
    elif args.section:
        expected = section_pages(args.section)
    else:
        sys.exit("error: say which pages the file must hold, with --section or --pages")
    label = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)
    readings = Path(args.readings) if args.readings else THESIS / "readings" / "rapidocr"
    ledger = Path(args.ledger) if args.ledger else THESIS / "ledger" / f"{path.stem}.json"
    judge = Path(args.judge) if args.judge else THESIS / "readings" / "judge.json"
    return label, path.read_text(encoding="utf-8"), expected, readings, ledger, judge


# ----------------------------------------------------------------------------
# read: the RapidOCR second reading, committed as JSON with its boxes
# ----------------------------------------------------------------------------
def _box(quad):
    xs = [p[0] for p in quad]
    ys = [p[1] for p in quad]
    return [int(round(min(xs))), int(round(min(ys))), int(round(max(xs))), int(round(max(ys)))]


def _segments(engine, png_path, dx=0, dy=0):
    """RapidOCR's segments of one image, boxes shifted by (dx, dy) into page pixels."""
    result = engine(str(png_path), return_word_box=True)
    segs, dropped = [], []
    if result.boxes is None:  # guard: nothing-read
        return segs, dropped
    for quad, text, score, words in zip(result.boxes, result.txts, result.scores,
                                        result.word_results):
        seg = {"text": text.strip(), "score": round(float(score), 4),
               "box": _shift(_box(quad), dx, dy),
               "words": [[w[0], _shift(_box(w[2]), dx, dy)] for w in words if w[0].strip()]}
        if score < MIN_SCORE or not seg["text"]:
            dropped.append({**seg, "why": "below MIN_SCORE"})
            continue
        if "".join(w for w, _ in seg["words"]) != seg["text"].replace(" ", ""):
            # No usable word boxes: one word per space-separated token, boxes shared out
            # by character count (the typewriter is monospaced).
            seg["words"] = _split_words(seg["text"], seg["box"])
        segs.append(seg)
    return segs, dropped


def _shift(box, dx, dy):
    return [box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy]


def _meets(a, b):
    """True when boxes a and b share any area."""
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def _centred(a, b):
    """True when the middle of box a lies in box b."""
    return b[0] <= (a[0] + a[2]) / 2 <= b[2] and b[1] <= (a[1] + a[3]) / 2 <= b[3]


def band_segments(page_segs, band_segs, meets=_meets):
    """A band's segments, cut to the words that meet no segment of the full-page read.

    A band re-reads a region of the page on its own, for a line the full-page read missed
    (RapidOCR's detector can skip a whole line beside an overbar). It adds only what the page
    read lacks: a word that meets a page segment is dropped, so nothing is read twice. meets is
    the test of a word's box against a segment's: any shared area, or for a reread (read_page)
    the word's middle, since the boxes of tilted lines set close together overlap.
    Returns (kept segments, dropped segments)."""
    kept, dropped = [], []
    for seg in band_segs:
        words = [w for w in seg["words"]
                 if not any(meets(w[1], s["box"]) for s in page_segs)]  # guard: band-overlap
        if len(words) < len(seg["words"]):
            dropped.append({**seg, "why": "band: meets the full-page read"})
        if words:
            boxes = [b for _, b in words]
            kept.append({"text": " ".join(w for w, _ in words), "score": seg["score"],
                         "box": [min(b[0] for b in boxes), min(b[1] for b in boxes),
                                 max(b[2] for b in boxes), max(b[3] for b in boxes)],
                         "words": words, "band": True})
    return kept, dropped


def lost(replaced, kept):
    """The replaced segments a reread does not cover: its words must hold both ends of each word
    replaced, at the word's mid-height and a third of its height in (or at its middle, if that
    is nearer). A third is less than a letter, but not zero, since two readings of one word give
    boxes a few pixels apart. Text the reread missed would otherwise leave the reading, and a
    master that skips it too would pass."""
    on = [w[1] for k in kept for w in k["words"]]

    def held(box):
        x0, y0, x1, y1 = box
        inset = min((y1 - y0) / 3, (x1 - x0) / 2)
        return all(any(b[0] <= x <= b[2] and b[1] <= (y0 + y1) / 2 <= b[3] for b in on)
                   for x in (x0 + inset, x1 - inset))
    return [s for s in replaced if not all(held(w[1]) for w in s["words"])]  # guard: reread-lost


def parse_bands(specs, labels):
    """--band or --reread specs, PAGE:X0,Y0,X1,Y1, as {page: [[x0, y0, x1, y1], ...]}. A box on
    a page that is not being read fails: silently skipping it would leave the reading without
    the line the box was asked to add."""
    boxes = {}
    for spec in specs or []:
        page, _, box = spec.partition(":")
        if page not in labels:  # guard: band-page
            raise SystemExit(f"--band/--reread {spec!r}: p. {page} is not among the pages being read")
        boxes.setdefault(page, []).append([int(v) for v in box.split(",")])
    return boxes


def band_files(render, boxes, dest, use):
    """Render each band box to dest/_band<n>.png with render(box, path), return use(bands)
    with bands [(x0, y0, path)], and remove the files afterwards, also when render or use
    raises, so a failed read leaves no band image where a commit could pick it up."""
    bands = []
    try:
        for n, box in enumerate(boxes):
            path = Path(dest) / f"_band{n}.png"
            bands.append((box[0], box[1], path))
            render(box, path)
        return use(bands)
    finally:
        for _, _, path in bands:  # guard: band-cleanup
            path.unlink(missing_ok=True)


def read_page(engine, png_path, height, roman=False, bands=(), rereads=()):
    """RapidOCR on one page image: lines of segments, each with its word boxes. roman: the page
    prints a lower-case roman page number (the front matter), so a top line that reads as one
    is dropped as the page number; on any other page such a line (`x`, `ii`) is text. bands:
    [(x0, y0, png path)], regions of the page read again on their own (band_segments).
    rereads: the boxes [x0, y0, x1, y1] of the first len(rereads) bands, whose reading replaces
    the page's: each page segment with its middle in one is dropped, for a line the full-page
    read got in part (`T` for T to the -1, or half a caption line). A reread that does not
    cover what it replaces (lost) fails, and so do a reread that replaces nothing and a page or
    a band that reads as nothing."""
    segs, dropped = _segments(engine, png_path)
    if not segs:  # guard: page-empty
        raise SystemExit("nothing was read on the page")
    replaced = [[] for _ in rereads]
    for n, box in enumerate(rereads):
        for s in [s for s in segs if _centred(s["box"], box)]:
            segs.remove(s)  # guard: reread-replaces
            replaced[n].append(s)
            dropped.append({**s, "why": "read again on its own"})
    extra = []
    for n, (x0, y0, path) in enumerate(bands):
        more, low = _segments(engine, path, x0, y0)
        # A line a later reread will bring back is that box's to read: a sliver of it is not kept.
        later = [s for r in replaced[n + 1:] for s in r]  # guard: reread-later
        kept, overlap = band_segments(segs + later + extra, more,
                                      _centred if n < len(rereads) else _meets)
        if n < len(rereads):
            if not replaced[n]:  # guard: reread-nothing
                raise SystemExit(f"--reread {rereads[n]}: no page segment has its middle in it")
            missed = lost(replaced[n], kept)
            gone = [s["text"] for s in missed]
            if gone:
                near = [s["text"] for s in overlap
                        if any(_meets(s["box"], m["box"]) for m in missed)]
                raise SystemExit(f"--reread {rereads[n]}: its own reading, "
                                 f"{[s['text'] for s in kept]}, does not cover {gone}"
                                 + (f"; dropped for meeting another segment: {near}, so take "
                                    "that segment into the box" if near else ""))
        elif not more:  # guard: band-empty
            raise SystemExit(f"--band at {x0},{y0}: nothing was read in it")
        extra += kept
        dropped += low + overlap
    segs += extra
    segs.sort(key=lambda s: (s["box"][1] + s["box"][3]) / 2)
    lines = []
    if segs:
        h = sorted(s["box"][3] - s["box"][1] for s in segs)[len(segs) // 2]
        cur = [segs[0]]
        for s in segs[1:]:
            mid = (s["box"][1] + s["box"][3]) / 2
            prev = (cur[-1]["box"][1] + cur[-1]["box"][3]) / 2
            if mid - prev > 0.5 * h:
                lines.append(cur)
                cur = [s]
            else:
                cur.append(s)
        lines.append(cur)
    kept = []
    for line in lines:
        line.sort(key=lambda s: s["box"][0])
        row_order(line, h)
        text = " ".join(s["text"] for s in line)
        # The printed page number: arabic, or a lower-case roman numeral on a front-matter page.
        number = r"[\d\s]+|[ivxlc]+" if roman else r"[\d\s]+"
        if line[0]["box"][1] < 0.1 * height and re.fullmatch(number, text):  # guard: roman-body
            dropped += [{**s, "why": "page number"} for s in line]
            continue
        kept.append(line)
    return kept, dropped


def row_order(line, h):
    """Put the printed rows of one line in order, upper row first.

    The line rule chains two printed rows into one line through a small mark between them
    (`stiffness k` / `v` / `(1 kip/ft = 14.6 kN/m)`), and sorting by x then mixes the rows.
    A segment at the line's left margin, a full half height below another there and under it,
    starts a new row. A subscript (`F` `a` `=`) sits beside its letter and does not, nor do a
    letter's two scripts, which have the letter to their left, higher than the lower one, nor
    a piece no taller than 0.6 of h, such as the `a` read under a joined `F_= 2`, or a mark
    over one. A speck counts for none of these; a mark as tall as a short letter still can.
    Each segment goes to the row start nearest to it in height, the upper one on a tie.
    Elsewhere, a segment goes after one it sits a full half height below, where the two
    overlap across.
    Known limits. Beside a stack that opens the line (`N/D = x`), or a script taller than
    0.6 of h read over or under a joined first piece, text lands out of place, since both look
    like two rows. And a superscript in a lower row can be nearer to the upper row, and lands
    at its end. In place; h is the median height.
    """
    def mid(s):
        return (s["box"][1] + s["box"][3]) / 2

    def over(a, b):
        """The two overlap across by more than half the narrower one."""
        overlap = min(a["box"][2], b["box"][2]) - max(a["box"][0], b["box"][0])
        return overlap > 0.5 * min(a["box"][2] - a["box"][0], b["box"][2] - b["box"][0])

    def below(a, b):
        """b is a full half height above a, and the two overlap across."""
        return over(a, b) and mid(b) < mid(a) - 0.5 * h  # guard: row-order

    def scripts(a, b):
        """a and b are a letter's superscript and subscript."""
        return any(mid(s) < mid(b) and s["box"][0] < b["box"][0] and not over(s, a)
                   and not over(s, b) for s in real)  # guard: row-scripts
    # A speck is no row's start and no letter; a short letter is over 0.4 of the height.
    real = [s for s in line if s["box"][3] - s["box"][1] > 0.4 * h] or line  # guard: row-speck
    left = min(s["box"][0] for s in real)
    starts = []
    for s in sorted((s for s in line if s["box"][0] - left < h), key=mid):  # guard: row-margin
        tall = s["box"][3] - s["box"][1] > 0.6 * h  # guard: row-under
        if tall and (not starts or below(s, starts[-1])
                     and not scripts(starts[-1], s)):  # guard: row-start
            starts.append(s)
    starts = starts or line[:1]  # guard: row-none (no tall piece at the margin: one row)
    # The sort is stable: within a row, the order by x that read_page() gave stays.
    line.sort(key=lambda s: min(range(len(starts)), key=lambda i: abs(mid(s) - mid(starts[i]))))
    for _ in range(len(line)):  # a bubble pass per segment: enough for any order
        for i in range(len(line) - 1):
            if below(line[i], line[i + 1]):
                line[i], line[i + 1] = line[i + 1], line[i]


def read_regions(label, engine, png_path, height, render, dest, boxes, rereads, roman=False):
    """read_page with the page's --band boxes and --reread boxes, each drawn by render(box,
    path): the part of the reading file that depends on them. An error names the page, label."""
    try:
        lines, dropped = band_files(
            render, rereads + boxes, dest,
            lambda bands: read_page(engine, png_path, height, roman=roman, bands=bands,
                                    rereads=rereads))
    except SystemExit as exc:
        raise SystemExit(f"p. {label}: {exc}") from None
    out = {"lines": lines, "dropped": dropped}
    if boxes:
        out["bands"] = boxes
    if rereads:
        out["rereads"] = rereads
    return out


def _split_words(text, box):
    x0, y0, x1, y1 = box
    step = (x1 - x0) / max(1, len(text))
    out, k = [], 0
    for m in re.finditer(r"\S+", text):
        out.append([m.group(0), [int(x0 + m.start() * step), y0, int(x0 + m.end() * step), y1]])
        k += 1
    return out


def cmd_read(args):
    import pymupdf
    from importlib.metadata import version
    from rapidocr import RapidOCR
    if args.reference:
        labels, dest = REFERENCE_PAGES, FIXTURES / "rapidocr"
    else:
        labels = parse_page_list(args.pages) if args.pages else section_pages(args.section)
        dest = Path(args.readings) if args.readings else THESIS / "readings" / "rapidocr"
    index = {page_label(p): p["index"] for p in page_map()["pages"]}
    band_boxes, reread_boxes = (parse_bands(specs, labels)  # 300 DPI page pixels
                                for specs in (args.band, args.reread))
    engine = RapidOCR(params={"Global.use_cls": False, "Global.log_level": "error"})
    doc = pymupdf.open(PDF)
    dest.mkdir(parents=True, exist_ok=True)
    tmp = dest / "_page.png"
    try:
        for label in labels:
            pix = doc[index[label]].get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
            pix.save(tmp)
            def render(box, path, page=doc[index[label]]):
                page.get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY,
                                clip=pymupdf.Rect(*box) * (72 / DPI)).save(path)

            out = {"page": label, "pdf_index": index[label], "dpi": DPI,
                   "size": [pix.width, pix.height],
                   "engine": f"rapidocr {version('rapidocr')}, onnxruntime "
                             f"{version('onnxruntime')}, use_cls off, min_score {MIN_SCORE}",
                   **read_regions(label, engine, tmp, pix.height, render, dest,
                                  band_boxes.get(label, []), reread_boxes.get(label, []),
                                  roman=bool(re.fullmatch(r"[ivxlc]+", label)))}
            (dest / f"{stem(label)}.json").write_text(
                json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                newline="\n")
            print(f"p. {label}: {len(out['lines'])} lines, {len(out['dropped'])} boxes dropped")
            for d in out["dropped"]:
                if d["why"] == "read again on its own":
                    print(f"  replaced {d['text']!r}")
    finally:
        tmp.unlink(missing_ok=True)
    return 0


# ----------------------------------------------------------------------------
# crops, judge-merge, settle: the blind third reading
# ----------------------------------------------------------------------------
def crop_pieces(window):
    """The crop of a window: one [x0, y0, x1, y1] box per reading line it touches."""
    reading = window["reading_obj"]
    by_line = {}
    for li, wi in window["words"]:
        flat = [w for seg in reading["lines"][li] for w in seg["words"]]
        by_line.setdefault(li, []).append(flat[wi][1])
    pieces = []
    for li in sorted(by_line):
        bs = by_line[li]
        pieces.append([min(b[0] for b in bs), min(b[1] for b in bs),
                       max(b[2] for b in bs), max(b[3] for b in bs)])
    return pieces


def crop_id(window):
    pieces = crop_pieces(window)
    if not pieces:
        return None
    key = json.dumps([window["reading_obj"]["pdf_index"], DPI, CROP_ZOOM, CROP_PAD, pieces])
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def render_crop(doc, window):
    import pymupdf
    from PIL import Image
    reading = window["reading_obj"]
    pix = doc[reading["pdf_index"]].get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
    page = Image.frombytes("L", (pix.width, pix.height), pix.samples)
    chars = [b for line in reading["lines"] for seg in line for _, b in seg["words"]]
    heights = sorted(b[3] - b[1] for b in chars)
    line_h = heights[len(heights) // 2]
    char_w = 30  # a pica typewriter at 300 DPI: 10 characters to the inch
    parts = []
    for x0, y0, x1, y1 in crop_pieces(window):
        px, py = int(CROP_PAD[0] * char_w), int(CROP_PAD[1] * line_h)
        box = (max(0, x0 - px), max(0, y0 - py), min(page.width, x1 + px),
               min(page.height, y1 + py))
        part = page.crop(box)
        parts.append(part.resize((part.width * CROP_ZOOM, part.height * CROP_ZOOM),
                                 Image.LANCZOS))
    gap = 24
    out = Image.new("L", (max(p.width for p in parts),
                          sum(p.height for p in parts) + gap * (len(parts) - 1)), 255)
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height + gap
    return out


def cmd_crops(args, plants=False):
    import pymupdf
    label, text, expected, rdir, lpath, jpath = resolve(args)
    readings = load_readings(rdir, expected)
    ledger, _ = load_ledger(lpath)
    if args.all:
        ledger = {"settled": [], "kept": ledger["kept"]}
    masters = [text]
    if args.reference and args.plants:
        masters += [planted for _, planted, _ in apply_plants(text)]
    judge = load_judge(jpath)
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(PDF)
    ids = {}
    for master in masters:
        for w in check_text(master, expected, readings, ledger)["windows"]:
            if "settled" in w:
                continue
            cid = crop_id(w)
            if cid and cid not in ids and (args.all or cid not in judge["readings"]):
                ids[cid] = w
    for cid, w in ids.items():
        render_crop(doc, w).save(out / f"{cid}.png")
    print(f"wrote {len(ids)} crops to {out}")
    return 0


def load_judge(path):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"prompt": JUDGE_PROMPT.relative_to(ROOT).as_posix(), "readings": {}}


def cmd_judge_merge(args):
    *_, jpath = resolve(args)
    judge = load_judge(jpath)
    new = json.loads(Path(args.results).read_text(encoding="utf-8"))
    sha = hashlib.sha256(JUDGE_PROMPT.read_bytes()).hexdigest()
    for cid, lines in new.items():
        if isinstance(lines, str):
            lines = [lines]
        judge["readings"][cid] = {"lines": lines, "model": args.model, "prompt_sha256": sha}
    judge["readings"] = dict(sorted(judge["readings"].items()))
    jpath.parent.mkdir(parents=True, exist_ok=True)
    jpath.write_text(json.dumps(judge, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                     newline="\n")
    where = jpath.relative_to(ROOT).as_posix() if jpath.is_relative_to(ROOT) else jpath
    print(f"{len(new)} judge readings merged into {where}")
    return 0


def verdict(window, judge):
    """What the blind judge says about one window: master, reading, split, or None."""
    cid = crop_id(window)
    r = judge["readings"].get(cid) if cid else None
    if r is None:
        return None, None
    lines = r["lines"]
    # The judge copies a line-end hyphen, so an exact match comes before one that may drop it.
    if "".join(c for x in lines for c in ocr_glyphs(x)) == window["reading"]:  # guard: judge-exact
        return "reading", lines
    if soft_equal(window["master"], lines):  # guard: judge-master
        return "master", lines
    if soft_equal(window["reading"], lines):
        return "reading", lines
    return "split", lines


def cmd_settle(args):
    label, text, expected, rdir, lpath, jpath = resolve(args)
    readings = load_readings(rdir, expected)
    ledger, bad = load_ledger(lpath)
    if bad:
        for f in bad:
            print(format_fail(label, f))
        return 1
    judge = load_judge(jpath)
    result = check_text(text, expected, readings, ledger)
    added, person = 0, []
    for w in result["windows"]:
        if "settled" in w:
            continue
        v, lines = verdict(w, judge)
        if v == "master":
            ledger["settled"].append({
                "page": w["page"], "master": w["master"], "reading": w["reading"],
                "before": w["before"], "after": w["after"], "scan": "master",
                "by": "blind judge", "evidence": f"crop {crop_id(w)} read {' / '.join(lines)!r}",
                "reason": "the judge read the crop exactly as the master has it"})
            added += 1
        else:
            person.append((w, v, lines))
    lpath.parent.mkdir(parents=True, exist_ok=True)
    lpath.write_text(json.dumps(ledger, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                     newline="\n")
    print(f"{added} disagreements settled by the blind judge and written to the ledger")
    for w, v, lines in person:
        why = {"reading": "the judge sides with the second reading",
               "split": "the judge agrees with neither",
               None: "no judge reading for this crop yet"}[v]
        print(f"PERSON {label} p. {w['page']} line {w['line']} master \"{w['master_src']}\" vs "
              f"second reading \"{w['reading_src']}\""
              + (f", judge read {' / '.join(lines)!r}" if lines else "") + f": {why} "
              f"(crop {crop_id(w)})")
    print(f"{len(person)} for a person")
    return 1 if person else 0


# ----------------------------------------------------------------------------
# fixtures: the acceptance test on the five reference pages
# ----------------------------------------------------------------------------
def apply_plants(text, path=FIXTURES / "plants.json"):
    """[(plant, planted text, (start, end) of the change in the planted text)]."""
    plants = json.loads(path.read_text(encoding="utf-8"))["plants"]
    pages, _ = parse_pages(text)
    out = []
    for p in plants:
        a, b = pages[p["page"]]
        body = text[a:b]
        if body.count(p["find"]) != 1:
            sys.exit(f"error: plant {p['id']}: {p['find']!r} is not exactly once on p. {p['page']}")
        at = a + body.index(p["find"])
        planted = text[:at] + p["replace"] + text[at + len(p["find"]):]
        out.append((p, planted, (at, at + len(p["replace"]))))
    return out


def _touches(text, src, a, b):
    """Does a window's master range [src) meet the change [a, b), across whitespace?"""
    lo, hi = src
    while lo > 0 and text[lo - 1].isspace():
        lo -= 1
    while hi < len(text) and text[hi].isspace():
        hi += 1
    return lo <= b and a <= hi


def cmd_check(args):
    label, text, expected, rdir, lpath, jpath = resolve(args)
    ledger, bad = load_ledger(lpath)
    result = check_text(text, expected, load_readings(rdir, expected), ledger,
                        judge=load_judge(jpath))
    result["fails"] = bad + result["fails"]
    return report(label, result, args.verbose)


def cmd_fixtures(args):
    text = reference_master()
    readings = load_readings(FIXTURES / "rapidocr", REFERENCE_PAGES)
    ledger, bad = load_ledger(FIXTURES / "ledger.json")
    judge = load_judge(FIXTURES / "judge.json")
    status = 0
    if bad:
        for f in bad:
            print(format_fail("reference pages", f))
        return 1
    clean = check_text(text, REFERENCE_PAGES, readings, ledger, judge=judge)
    print("## The verified fixture: the five reference pages")
    if report("reference pages", clean) or clean["notes"]:
        status = 1
    # How the judge did on the real disagreements, before any ledger entry.
    raw = check_text(text, REFERENCE_PAGES, readings, {"settled": [], "kept": []})
    tally = {}
    for w in raw["windows"]:
        v, _ = verdict(w, judge)
        tally.setdefault(w["page"], {"master": 0, "reading": 0, "split": 0, None: 0})[v] += 1
    print("\n## The blind judge on the real disagreements (the reference is the truth)")
    print("| Page | Disagreements | Judge agrees with the reference | Sides with RapidOCR "
          "| Split | No judge reading |")
    print("|---|---|---|---|---|---|")
    total = {"master": 0, "reading": 0, "split": 0, None: 0}
    for page in REFERENCE_PAGES:
        t = tally.get(page, {"master": 0, "reading": 0, "split": 0, None: 0})
        for k in total:
            total[k] += t[k]
        print(f"| p. {page} | {sum(t.values())} | {t['master']} | {t['reading']} | "
              f"{t['split']} | {t[None]} |")
    print(f"| **All** | {sum(total.values())} | {total['master']} | {total['reading']} | "
          f"{total['split']} | {total[None]} |")
    if total["reading"] or total[None]:
        status = 1
    print("\n## Planted errors")
    print("| Plant | Page | What was planted | Flagged | FAIL line | Judge read | Verdict |")
    print("|---|---|---|---|---|---|---|")
    clean_pages, _ = parse_pages(text)
    for plant, planted, (a, b) in apply_plants(text):
        res = check_text(planted, REFERENCE_PAGES, readings, ledger, judge=judge)
        hits = [f for f in res["fails"] if "window" in f and _touches(planted, f["window"]["src"], a, b)]
        kept = [f for f in res["fails"] if f["type"] == "kept" and f["page"] == plant["page"]]
        flagged = bool(hits or kept)
        line, read, verdict_s = "-", "-", "-"
        if hits:
            line = format_fail("reference pages", hits[0])
            v, lines = verdict(hits[0]["window"], judge)
            read = " / ".join(lines) if lines else "(none)"
            verdict_s = {"master": "CONFIRMED the planted error", "reading": "sides with the scan",
                         "split": "split: to a person", None: "no judge reading"}[v]
            if v == "master" or v is None:
                status = 1
        elif kept:
            line = format_fail("reference pages", kept[0])
            verdict_s = "not asked: the kept-typo guard needs no reading"
        if plant["expect"] == "flag" and not flagged:
            status = 1
        tag = "yes" if flagged else "NO"
        if plant["expect"] == "limit":
            tag += " (known limit)"
        print(f"| {plant['id']} | {plant['page']} | {plant['note']} | {tag} | `{line}` | "
              f"{read} | {verdict_s} |")
    print("\n## Pages with a table or a figure (SE-30)")
    status |= region_fixtures()
    print("\n## Unnumbered divider pages (SE-31)")
    status |= divider_fixtures()
    print("\n## The list of tables (SE-32)")
    status |= list_fixtures()
    print("\nfixtures " + ("passed" if status == 0 else "FAILED"))
    return status


def region_fixtures():
    """pp. 68 and 97 must pass with their ledger, and every planted error must fail."""
    text = region_master()
    readings = load_readings(REGION_FIXTURES / "rapidocr", REGION_PAGES)
    ledger, bad = load_ledger(REGION_FIXTURES / "ledger.json")
    judge = load_judge(REGION_FIXTURES / "judge.json")
    status = 1 if bad else 0
    clean = check_text(text, REGION_PAGES, readings, ledger, judge=judge)
    if report("table and figure pages", clean) or clean["notes"]:
        status = 1
    print("| Plant | Page | What was planted | Flagged | First FAIL line |")
    print("|---|---|---|---|---|")
    for plant, planted, _ in apply_plants(text, REGION_FIXTURES / "plants.json"):
        res = check_text(planted, REGION_PAGES, readings, ledger, judge=judge)
        if not res["fails"]:
            status = 1
        shown = sorted(res["fails"], key=lambda f: f["type"] == "count")
        line = format_fail("table and figure pages", shown[0]) if shown else "-"
        print(f"| {plant['id']} | {plant['page']} | {plant['note']} | "
              f"{'yes' if res['fails'] else 'NO'} | `{line}` |")
    return status


# Two real divider pages with no printed number (SE-31): the acknowledgements divider (PDF
# index 3) and Chapter I's (PDF index 20), transcribed as printed, with their RapidOCR
# readings, judge readings, ledger and planted errors in tests/prose/dividers/.
DIVIDER_FIXTURES = FIXTURES / "dividers"
DIVIDER_PAGES = ["idx 3", "idx 20"]


def divider_master():
    return "".join(f"<!-- page {p} -->\n\n"
                   + (DIVIDER_FIXTURES / f"{stem(p)}.md").read_text(encoding="utf-8").rstrip("\n")
                   + "\n\n" for p in DIVIDER_PAGES)


def divider_fixtures():
    """The two divider pages must pass with their ledger, and every planted error must fail."""
    text = divider_master()
    readings = load_readings(DIVIDER_FIXTURES / "rapidocr", DIVIDER_PAGES)
    ledger, bad = load_ledger(DIVIDER_FIXTURES / "ledger.json")
    judge = load_judge(DIVIDER_FIXTURES / "judge.json")
    status = 1 if bad else 0
    clean = check_text(text, DIVIDER_PAGES, readings, ledger, judge=judge)
    if report("divider pages", clean) or clean["notes"]:
        status = 1
    print("| Plant | Page | What was planted | Flagged | First FAIL line |")
    print("|---|---|---|---|---|")
    for plant, planted, _ in apply_plants(text, DIVIDER_FIXTURES / "plants.json"):
        res = check_text(planted, DIVIDER_PAGES, readings, ledger, judge=judge)
        if not res["fails"]:
            status = 1
        shown = sorted(res["fails"], key=lambda f: f["type"] == "count")
        line = format_fail("divider pages", shown[0]) if shown else "-"
        print(f"| {plant['id']} | {plant['page']} | {plant['note']} | "
              f"{'yes' if res['fails'] else 'NO'} | `{line}` |")
    return status


def list_fixtures():
    """pp. viii and ix must pass with their ledger, and every planted error must fail."""
    text = list_master()
    readings = load_readings(LIST_FIXTURES / "rapidocr", LIST_PAGES)
    ledger, bad = load_ledger(LIST_FIXTURES / "ledger.json")
    judge = load_judge(LIST_FIXTURES / "judge.json")
    status = 1 if bad else 0
    clean = check_text(text, LIST_PAGES, readings, ledger, judge=judge)
    if report("list of tables", clean) or clean["notes"]:
        status = 1
    print("| Plant | Page | What was planted | Flagged | First FAIL line |")
    print("|---|---|---|---|---|")
    for plant, planted, _ in apply_plants(text, LIST_FIXTURES / "plants.json"):
        res = check_text(planted, LIST_PAGES, readings, ledger, judge=judge)
        if not res["fails"]:
            status = 1
        shown = sorted(res["fails"], key=lambda f: f["type"] == "count")
        line = format_fail("list of tables", shown[0]) if shown else "-"
        print(f"| {plant['id']} | {plant['page']} | {plant['note']} | "
              f"{'yes' if res['fails'] else 'NO'} | `{line}` |")
    return status


# ----------------------------------------------------------------------------
# Self-test: every guard on synthetic inputs, no scan and no committed reading needed
# ----------------------------------------------------------------------------
def synthetic_reading(lines, pdf_index=0):
    """A reading whose words sit on a monospaced grid, one line per string."""
    out = []
    for li, line in enumerate(lines):
        words, y = [], 100 + 60 * li
        for m in re.finditer(r"\S+", line):
            words.append([m.group(0), [30 * m.start(), y, 30 * m.end(), y + 40]])
        out.append([{"text": line, "score": 1.0, "box": [0, y, 30 * len(line), y + 40],
                     "words": words}])
    return {"page": "1", "pdf_index": pdf_index, "dpi": DPI, "size": [2550, 3300],
            "engine": "synthetic", "lines": out, "dropped": []}


SETTLED_OK = {"page": "1", "master": "a", "reading": "b", "before": "", "after": "",
              "scan": "master", "by": "blind judge", "evidence": "x", "reason": "x"}


def self_check():
    """Each fail-closed case must trip its own guard (its FAIL type), and nothing else.

    Deleting a `# guard:` line, or making its condition never true, makes a case here fail.
    """
    import contextlib
    import io
    from types import SimpleNamespace

    # read_page: a top line reading as a roman numeral is the page number only on a roman page.
    def stub(_path, return_word_box=True):
        quad = [[100, 10], [120, 10], [120, 30], [100, 30]]
        return SimpleNamespace(boxes=[quad], txts=["x"], scores=[0.99],
                               word_results=[[("x", 0.99, quad)]])
    _, dropped = read_page(stub, "p.png", 1000, roman=False)
    if dropped:
        sys.exit(f"self-check: case 'roman-body': a body page dropped {dropped}")
    _, dropped = read_page(stub, "p.png", 1000, roman=True)
    if [d["why"] for d in dropped] != ["page number"]:
        sys.exit(f"self-check: case 'roman-front': a roman page kept its number: {dropped}")

    # read_page: three rows chained into one line by subscripts between them keep row order,
    # though each lower row starts a pixel further left.
    def rows(_path, return_word_box=True):
        spans = [("low", 100, 500, 172, 212), ("mid", 101, 500, 136, 176),
                 ("top", 102, 280, 100, 140), ("v", 600, 620, 118, 158),
                 ("w", 630, 650, 154, 194)]
        quads = [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for _, x0, x1, y0, y1 in spans]
        return SimpleNamespace(boxes=quads, txts=[t for t, *_ in spans], scores=[0.99] * 5,
                               word_results=[[(t, 0.99, q)] for (t, *_), q in
                                             zip(spans, quads)])
    got = [[seg["text"] for seg in line] for line in read_page(rows, "p.png", 1000)[0]]
    if got != [["top", "v", "mid", "w", "low"]]:
        sys.exit(f"self-check: case 'row-order': the rows read as {got}")
    # read_page bands: a band read again on its own adds the words the page read missed, in
    # page pixels, and drops a word that meets a segment the page read already has.
    def banded(path, return_word_box=True):
        if str(path) == "p.png":  # the page read: only the last word of row 1
            spans = [("equation:", 900, 1000, 100, 140)]
        else:  # the band, cut at (100, 90): the whole row, which repeats "equation:"
            spans = [("ing", 0, 100, 10, 50), ("effect", 120, 300, 20, 60),
                     ("equation:", 800, 900, 10, 50)]
        quads = [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for _, x0, x1, y0, y1 in spans]
        return SimpleNamespace(boxes=[[quads[0][0], quads[-1][1], quads[-1][2], quads[0][3]]],
                               txts=[" ".join(t for t, *_ in spans)], scores=[0.99],
                               word_results=[[(t, 0.99, q) for (t, *_), q in
                                              zip(spans, quads)]])
    lines, dropped = read_page(banded, "p.png", 1000, bands=[(100, 90, "b.png")])
    got = [[(seg["text"], seg["box"]) for seg in line] for line in lines]
    if got != [[("ing effect", [100, 100, 400, 150]), ("equation:", [900, 100, 1000, 140])]]:
        sys.exit(f"self-check: case 'band': the banded page read as {got}")
    if lines[0][0]["words"] != [["ing", [100, 100, 200, 140]], ["effect", [220, 110, 400, 150]]]:
        sys.exit(f"self-check: case 'band': the band kept the words {lines[0][0]['words']}")
    if [(d["why"], d["box"]) for d in dropped] != [("band: meets the full-page read",
                                                    [100, 100, 1000, 140])]:
        sys.exit(f"self-check: case 'band-overlap': dropped {dropped}")
    # Two bands over the same row: the second adds nothing the first already read.
    lines, dropped = read_page(banded, "p.png", 1000,
                               bands=[(100, 90, "b.png"), (100, 90, "b.png")])
    got = [[(seg["text"], seg["box"]) for seg in line] for line in lines]
    if got != [[("ing effect", [100, 100, 400, 150]), ("equation:", [900, 100, 1000, 140])]]:
        sys.exit(f"self-check: case 'band-twice': two overlapping bands read as {got}")
    # reread: a region's own reading replaces the page segments whose middle lies in it, and
    # only a word whose middle lies in a segment that stays is dropped, not one that touches it.
    def reread(path, return_word_box=True):
        if str(path) == "p.png":
            spans = [("above", 100, 300, 60, 105), ("T", 100, 120, 100, 140),
                     ("far", 500, 600, 100, 140), ("below", 100, 300, 138, 180)]
        else:  # the region, cut at (90, 95): a sliver of the line below, and the whole row
            spans = [("T-1", 10, 60, 5, 45), ("bel", 10, 60, 50, 60)]
        quads = [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for _, x0, x1, y0, y1 in spans]
        return SimpleNamespace(boxes=quads, txts=[t for t, *_ in spans], scores=[0.99] * len(spans),
                               word_results=[[(t, 0.99, q)] for (t, *_), q in
                                             zip(spans, quads)])
    lines, dropped = read_page(reread, "p.png", 1000, bands=[(90, 95, "b.png")],
                               rereads=[[90, 95, 320, 142]])
    if [[seg["text"] for seg in line] for line in lines] != [["above"], ["T-1", "far"], ["below"]]:
        sys.exit(f"self-check: case 'reread': the page read as {lines}")
    if [(d["text"], d["why"]) for d in dropped] != [
            ("T", "read again on its own"), ("bel", "band: meets the full-page read")]:
        sys.exit(f"self-check: case 'reread': dropped {dropped}")
    # A reread that misses what it replaces fails: nothing read, another line only, half the line.
    # A sliver dropped from a line that was not missed is no part of the error.
    for spans in ([], [("x", 10, 90, 60, 90)], [("bel", 10, 60, 50, 60)], [("T", 10, 19, 5, 45)], [("T", 21, 30, 5, 45)],
                  [("T", 10, 30, 26, 45)], [("T", 10, 30, 5, 24)]):
        def partly(path, return_word_box=True, spans=spans):
            if str(path) == "p.png":
                return reread(path)
            quads = [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for _, x0, x1, y0, y1 in spans]
            return SimpleNamespace(boxes=quads or None, txts=[t for t, *_ in spans],
                                   scores=[0.99] * len(spans),
                                   word_results=[[(t, 0.99, q)] for (t, *_), q in
                                                 zip(spans, quads)])
        try:
            read_page(partly, "p.png", 1000, bands=[(90, 95, "b.png")],
                      rereads=[[90, 95, 320, 142]])
        except SystemExit as exc:
            if str(exc).endswith("does not cover ['T']"):
                continue
        sys.exit(f"self-check: case 'reread-lost': a reread that read {spans} replaced a line")
    # The cover rule, on a line 40 high, so the ends of a word are 13 pixels in; `1` is narrow.
    # The segment's own box is padded, as RapidOCR's are, and must not count.
    words = [["the", [20, 0, 110, 40]], ["1", [140, 0, 160, 40]], ["not", [200, 0, 290, 40]]]
    line = [{"text": "the 1 not", "box": [0, 0, 310, 40], "words": words}]

    def moved(n, box):
        return [{"words": words[:n] + [["x", box]] + words[n + 1:]}]
    for name, kept, want in (
            ("the same reading", [{"words": words}], False),
            ("one word for all three", [{"words": [["the1not", [20, 0, 290, 40]]]}], False),
            ("the ends just covered", moved(2, [213, 0, 277, 40]), False),
            ("the start of a word cut", moved(2, [214, 0, 290, 40]), True),
            ("the end of a word cut", moved(2, [200, 0, 276, 40]), True),
            ("the last word lost", [{"words": words[:2]}], True),
            ("a middle word lost", [{"words": [words[0], words[2]]}], True),
            ("the first word lost", [{"words": words[1:]}], True),
            ("a narrow word a few pixels off", moved(1, [147, 0, 167, 40]), False),
            ("the words in two segments", [{"words": words[:1]}, {"words": words[1:]}], False),
            ("a word whose own height is off the line's middle",
             moved(1, [140, 22, 160, 60]), True),
            ("nothing read", [], True)):
        if bool(lost(line, kept)) != want:
            sys.exit(f"self-check: case 'reread-lost': {name}: lost should be {want}")
    # A page, or a plain band, that reads as nothing fails: its lines would be missing unseen.
    nothing = SimpleNamespace(boxes=None, txts=None, scores=None, word_results=None)
    for empty, bands, want in (("p.png", [], "nothing was read on the page"),
                               ("b.png", [(90, 95, "b.png")],
                                "--band at 90,95: nothing was read in it")):
        try:
            read_page(lambda path, return_word_box=True: nothing if str(path) == empty
                      else reread(path), "p.png", 1000, bands=bands)
            got = "nothing raised"
        except SystemExit as exc:
            got = str(exc)
        if got != want:
            sys.exit(f"self-check: case 'read-empty': {empty}: {got}")
    # Each reread answers for its own box: the first is good, the second reads nothing.
    def second_empty(path, return_word_box=True):
        if str(path) == "c.png":
            return nothing
        return reread(path)
    try:
        read_page(second_empty, "p.png", 1000, bands=[(90, 95, "b.png"), (490, 95, "c.png")],
                  rereads=[[90, 95, 320, 142], [490, 95, 610, 142]])
        got = "nothing raised"
    except SystemExit as exc:
        got = str(exc)
    if got != "--reread [490, 95, 610, 142]: its own reading, [], does not cover ['far']":
        sys.exit(f"self-check: case 'reread-lost': the second box: {got}")
    # A raised mark whose middle lies in a neighbour's box: the error says to take that in too.
    def raised(path, return_word_box=True):
        spans = ([("under", 100, 300, 110, 160), ("T", 200, 220, 100, 130)]
                 if str(path) == "p.png" else [("T", 5, 25, 5, 35)])
        quads = [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for _, x0, x1, y0, y1 in spans]
        return SimpleNamespace(boxes=quads, txts=[t for t, *_ in spans], scores=[0.99] * len(spans),
                               word_results=[[(t, 0.99, q)] for (t, *_), q in zip(spans, quads)])
    try:
        read_page(raised, "p.png", 1000, bands=[(195, 95, "b.png")], rereads=[[195, 95, 225, 132]])
        got = "nothing raised"
    except SystemExit as exc:
        got = str(exc)
    if got != ("--reread [195, 95, 225, 132]: its own reading, [], does not cover ['T']; dropped for "
               "meeting another segment: ['T'], so take that segment into the box"):
        sys.exit(f"self-check: case 'reread-near': {got}")
    # A reread over blank paper, or beside every line's middle, replaces nothing and fails.
    try:
        read_page(second_empty, "p.png", 1000, bands=[(90, 95, "b.png"), (700, 95, "c.png")],
                  rereads=[[90, 95, 320, 142], [700, 95, 800, 142]])
        got = "nothing raised"
    except SystemExit as exc:
        got = str(exc)
    if got != "--reread [700, 95, 800, 142]: no page segment has its middle in it":
        sys.exit(f"self-check: case 'reread-nothing': {got}")

    # Rereads of two lines set close together: each box also cuts a sliver of the other line,
    # and in either order each line is read once, by its own box.
    def close(path, return_word_box=True):
        spans = {"p.png": [("one", 100, 200, 100, 140), ("two", 100, 200, 145, 185)],
                 "1.png": [("one", 0, 100, 0, 40), ("tw", 0, 60, 45, 60)],  # cut at (100, 100)
                 "2.png": [("on", 0, 60, 0, 15), ("two", 0, 100, 20, 60)]}[str(path)]  # (100, 125)
        quads = [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for _, x0, x1, y0, y1 in spans]
        return SimpleNamespace(boxes=quads, txts=[t for t, *_ in spans], scores=[0.99] * 2,
                               word_results=[[(t, 0.99, q)] for (t, *_), q in
                                             zip(spans, quads)])
    both = [((100, 100, "1.png"), [90, 95, 210, 142]), ((100, 125, "2.png"), [90, 143, 210, 190])]
    for order in (both, both[::-1]):
        lines, _ = read_page(close, "p.png", 2000, bands=[b for b, _ in order],
                             rereads=[box for _, box in order])
        if [[seg["text"] for seg in line] for line in lines] != [["one"], ["two"]]:
            sys.exit(f"self-check: case 'reread-later': two close lines read as {lines}")
    # The same region as a plain band adds nothing: every word meets a page segment.
    lines, _ = read_page(reread, "p.png", 1000, bands=[(90, 95, "b.png")])
    if [[seg["text"] for seg in line] for line in lines] != [["above"], ["T", "far"], ["below"]]:
        sys.exit(f"self-check: case 'reread': the plain band read as {lines}")
    # read_regions: the rereads go first, and the file records which boxes were which.
    with tempfile.TemporaryDirectory() as td:
        drawn = []

        def note(box, path):
            drawn.append(box)
            Path(path).write_bytes(b"png")
        out = read_regions("8", lambda path, **kw: reread(
            "b.png" if "band0" in str(path) else "none" if "band" in str(path) else path, **kw),
                           "p.png", 1000, note, td, [[700, 1, 800, 9]], [[90, 95, 320, 142]])
        if drawn != [[90, 95, 320, 142], [700, 1, 800, 9]] or (out["bands"], out["rereads"]) != (
                [[700, 1, 800, 9]], [[90, 95, 320, 142]]):
            sys.exit(f"self-check: case 'read-regions': drew {drawn}, recorded {out}")
        if "read again on its own" not in [d["why"] for d in out["dropped"]]:
            sys.exit(f"self-check: case 'read-regions': the reread was not used: {out['lines']}")
        out = read_regions("8", reread, "p.png", 1000, note, td, [], [])
        if set(out) != {"lines", "dropped"}:
            sys.exit(f"self-check: case 'read-regions': a page with no box recorded {set(out)}")
        for box, key in (([90, 95, 320, 142], "rereads"), ([700, 1, 800, 9], "bands")):
            out = read_regions("8", lambda path, **kw: reread(
                "b.png" if "band" in str(path) else path, **kw), "p.png", 1000, note, td,
                               *(([], [box]) if key == "rereads" else ([box], [])))
            if set(out) != {"lines", "dropped", key}:
                sys.exit(f"self-check: case 'read-regions': {key} alone recorded {set(out)}")
        try:
            read_regions("8", lambda path, **kw: nothing, "p.png", 1000, note, td, [], [])
            got = "nothing raised"
        except SystemExit as exc:
            got = str(exc)
        if got != "p. 8: nothing was read on the page":
            sys.exit(f"self-check: case 'read-regions': the error names no page: {got}")
        for roman, why in ((False, []), (True, ["page number"])):
            out = read_regions("8", stub, "p.png", 1000, note, td, [], [], roman=roman)
            if [d["why"] for d in out["dropped"]] != why:
                sys.exit(f"self-check: case 'read-regions': roman={roman} dropped {out['dropped']}")
    # band-page: a --band on a page that is not being read fails rather than being skipped.
    if parse_bands(["17:1,2,3,4", "17:5,6,7,8"], ["17", "29"]) != {"17": [[1, 2, 3, 4],
                                                                      [5, 6, 7, 8]]}:
        sys.exit("self-check: case 'band-page': a good --band was misread")
    try:
        parse_bands(["71:1,2,3,4"], ["17", "29"])
        sys.exit("self-check: case 'band-page': a --band on a page not read was accepted")
    except SystemExit as err:
        if "--band/--reread '71:1,2,3,4': p. 71 is not among" not in str(err):
            raise
    # band-cleanup: the band images are gone after the read, also when the read raises.
    with tempfile.TemporaryDirectory() as td:
        seen = []

        def draw(box, path):
            Path(path).write_bytes(b"png")

        def peek(bands):
            seen.extend(Path(p).exists() for _, _, p in bands)
            return [x0 for x0, _, _ in bands]

        def boom(bands):
            raise RuntimeError("RapidOCR failed")

        if band_files(draw, [[5, 6, 7, 8], [9, 1, 2, 3]], td, peek) != [5, 9] or seen != [True,
                                                                                      True]:
            sys.exit(f"self-check: case 'band-cleanup': the bands were not drawn ({seen})")
        if list(Path(td).iterdir()):
            sys.exit("self-check: case 'band-cleanup': band images left after a read")
        try:
            band_files(draw, [[5, 6, 7, 8], [9, 1, 2, 3]], td, boom)
        except RuntimeError:
            pass
        if list(Path(td).iterdir()):
            sys.exit("self-check: case 'band-cleanup': band images left after a failed read")
    # _meets: boxes that only touch at an edge share no area.
    if (_meets([0, 0, 10, 10], [10, 0, 20, 10]) or _meets([0, 0, 10, 10], [0, 10, 10, 20])
            or not _meets([0, 0, 10, 10], [9, 9, 20, 20])):
        sys.exit("self-check: case 'band-meets': _meets is wrong at an edge")
    # row_order: a row is a full half height above, measured at the middles of the boxes.
    for case, boxes, want in [("row-same", [[0, 110, 100, 150], [0, 100, 100, 140]], "ab"),
                              ("row-middle", [[0, 100, 100, 260], [0, 130, 100, 170]], "ba"),
                              # The lower row's end sits under nothing it overlaps.
                              ("row-start", [[0, 122, 60, 162], [2, 100, 300, 140],
                                             [70, 124, 160, 164], [310, 101, 400, 141]], "bdac"),
                              # Two heights away from the margin are one row: `x^2 y_i`.
                              ("row-margin", [[0, 100, 100, 140], [110, 85, 130, 115],
                                              [140, 122, 160, 152]], "abc"),
                              # A subscript beside the line's first letter: `F_a = 2`.
                              ("row-subscript", [[0, 100, 30, 140], [28, 130, 50, 160],
                                                 [60, 100, 90, 140]], "abc"),
                              # A first letter with two scripts: `K_e^T = `.
                              ("row-scripts", [[0, 100, 30, 140], [31, 80, 50, 105],
                                               [31, 130, 50, 155], [60, 100, 90, 140]], "abcd"),
                              # The same after a short letter: `ω_i^2 = `.
                              ("row-scripts", [[0, 111, 30, 131], [31, 80, 50, 105],
                                               [31, 130, 50, 155], [60, 100, 90, 140]], "abcd"),
                              # Two rows, with a speck left of both and level with the lower.
                              ("row-speck", [[0, 145, 10, 155], [12, 100, 300, 140],
                                             [13, 130, 60, 170], [310, 100, 400, 140]], "bdac"),
                              # The same, with the speck level with the upper row.
                              ("row-speck", [[0, 118, 10, 128], [12, 100, 300, 140],
                                             [13, 130, 60, 170], [310, 100, 400, 140]], "abdc"),
                              # And with the speck a little above the upper row's middle.
                              ("row-speck", [[0, 112, 10, 122], [12, 100, 300, 140],
                                             [13, 130, 60, 170], [310, 100, 400, 140]], "abdc"),
                              # A first letter with two scripts and a speck above it.
                              ("row-speck", [[0, 114, 30, 140], [12, 80, 26, 94],
                                             [30, 84, 54, 104], [28, 128, 68, 154]], "bacd"),
                              # A speck further left than the margin of the two rows.
                              ("row-speck", [[0, 113, 10, 127], [45, 100, 300, 140],
                                             [46, 130, 90, 170], [310, 100, 400, 140]], "abdc"),
                              # A lower row of two pieces, its first under the upper row.
                              ("row-letter", [[0, 118, 30, 158], [5, 100, 300, 140],
                                              [35, 125, 300, 165]], "bac"),
                              # A lower row of three pieces, two of them near the margin.
                              ("row-letter", [[0, 122, 30, 162], [5, 100, 300, 140],
                                              [35, 125, 60, 165], [70, 122, 300, 162]], "bacd"),
                              # An indented row, then a row that starts `K^2`.
                              ("row-indent", [[0, 130, 30, 170], [35, 60, 300, 100],
                                              [31, 115, 50, 140]], "bac"),
                              # `K^2 =`, then a row under it whose start is a pixel further in.
                              ("row-power", [[0, 100, 30, 140], [2, 135, 45, 175],
                                             [31, 80, 50, 105], [60, 100, 90, 140]], "acdb"),
                              # A stack away from the margin, lowest first: `k = N/D x`.
                              ("row-stack", [[0, 100, 30, 140], [60, 140, 90, 180],
                                             [61, 100, 91, 140], [62, 60, 92, 100],
                                             [120, 100, 150, 140]], "adcbe"),
                              # A subscript read under a piece that joins its letter to
                              # the rest of the formula, `F_= 2` over `a`, then `(3.1)`.
                              ("row-under", [[0, 100, 200, 140], [30, 133, 55, 155],
                                             [300, 102, 400, 142]], "abc"),
                              ("row-under", [[0, 100, 200, 140], [30, 133, 55, 157],
                                             [300, 102, 400, 142]], "abc"),
                              # The same just past the margin, as on p. 54, and taller.
                              ("row-margin", [[0, 100, 200, 140], [50, 130, 75, 155],
                                              [300, 102, 400, 142]], "abc"),
                              # Superscripts over and after a joined piece.
                              ("row-over", [[0, 100, 200, 140], [30, 80, 55, 104],
                                            [205, 80, 225, 104], [240, 90, 260, 126],
                                            [300, 100, 400, 140]], "bacde"),
                              # No piece at the margin is tall: one row.
                              ("row-none", [[0, 90, 20, 110], [0, 116, 20, 136],
                                            [45, 100, 100, 140]], "abc"),
                              # A known limit: a taller subscript under a joined piece.
                              ("row-under", [[0, 100, 200, 140], [30, 126, 55, 156],
                                             [300, 104, 400, 144]], "acb"),
                              # The known limit, `N/D = x`: `= x` lands after `N`.
                              ("row-stack", [[0, 80, 60, 112], [1, 116, 60, 148],
                                             [80, 100, 200, 128]], "acb")]:
        line = [{"text": t, "box": b} for t, b in zip("abcde", boxes)]
        row_order(line, 40)
        if "".join(seg["text"] for seg in line) != want:
            sys.exit(f"self-check: case '{case}': row_order gave {line}")
    lines1 = ["The purpose of this study is the develop-", "ment of a versatile procedure",
              "for rectangular structural patterns which", "includes a generation of mass."]
    lines2 = ["Thus a more economical analysis can be", "performed for [K22] here."]
    master1 = ("The purpose of this study is the development of a versatile procedure "
               "for rectangular structural patterns which includes a generation of mass.")
    master2 = ("Thus a more economical analysis can be\n\n$$[K] = [T]^T \\tag{2.1}$$\n\n"
               "performed for $[K_{22}]$ here.")
    r2_lines = lines2[:1] + ["[K]=[T]T (2.1)"] + lines2[1:]
    readings = {"1": synthetic_reading(lines1), "2": synthetic_reading(r2_lines)}
    # A superscript RapidOCR set on a line of its own, just above the equation: it belongs to
    # the displayed equation, so the clean case must not flag it (display-neighbour).
    sup = [60, 142, 90, 158]
    readings["2"]["lines"].insert(1, [{"text": "1", "score": 1.0, "box": sup,
                                       "words": [["1", sup]]}])
    empty = {"settled": [], "kept": []}
    base = f"<!-- page 1 -->\n\n{master1}\n\n<!-- page 2 -->\n\n{master2}\n"
    clean = check_text(base, ["1", "2"], readings, empty)
    if clean["fails"] or clean["windows"]:
        sys.exit(f"self-check: the clean synthetic case failed: {clean['fails']}")
    # The glyph rule is the scorer's: on the reference pages it must give the same glyphs.
    for p in REFERENCE_PAGES:
        md = (REFERENCE / f"{stem(p)}.md").read_text(encoding="utf-8")
        if [(c, k) for c, k, *_ in master_glyphs(md)] != ocr_ab.glyphs(md):
            sys.exit(f"self-check: glyphs differ from tools/ocr_ab.py on reference p. {p}")
    # A positive case for the display rule: a wrong equation is phase 3's, not this check's.
    eq = check_text(base.replace("[T]^T", "[T]^{-1}"), ["1", "2"], readings, empty)
    if eq["fails"]:
        sys.exit(f"self-check: a displayed-equation difference failed the prose check: "
                 f"{eq['fails']}")

    def sub(old, new, text=base):
        if text.count(old) != 1:
            sys.exit(f"self-check: bad case text {old!r}")
        return text.replace(old, new)
    kept_entry = {"page": "1", "before": "", "master": "versatile", "after": "", "reason": "t"}
    cases = [  # (case, the FAIL type it must produce, master text, expected pages, ledger)
        ("changed", "changed", sub("versatile", "versatlle"), None, None),
        ("extra", "extra", sub("of mass.", "of the mass."), None, None),
        ("missing", "missing", sub("economical analysis", "analysis"), None, None),
        ("line", "line", sub("for rectangular structural patterns which ", ""), None, None),
        ("inline", "changed", sub("$[K_{22}]$", "$[K_{12}]$"), None, None),
        ("marker-malformed", "marker", sub("<!-- page 2 -->", "<!-- page 2 -->\n<!--page 3-->"),
         None, None),
        ("before-marker", "marker", "Stray.\n" + base, None, None),
        ("page-duplicate", "page", base + "<!-- page 2 -->\n", None, None),
        ("page-order", "page", f"<!-- page 2 -->\n\n{master2}\n\n<!-- page 1 -->\n\n{master1}\n",
         None, None),
        ("page-missing", "page", base, ["1", "2", "3"], None),
        ("page-extra", "page", base, ["1"], None),
        ("no-reading", "reading", base + "<!-- page 3 -->\n", ["1", "2", "3"], None),
        ("count", "count", sub("of mass.", "of mass. " + "Extra words here. " * 2), None, None),
        ("kept", "kept", sub("versatile", "versatile"), None,
         {"settled": [], "kept": [{**kept_entry, "master": "versatlle"}]}),
        ("ledger-invalid", "ledger", base, None, "invalid"),
        ("kept-invalid", "ledger", base, None, "kept-invalid"),
        ("ledger-by", "ledger", base, None, "by-unknown"),
        ("ledger-by-type", "ledger", base, None, "by-list"),
        ("comment-unclosed", "marker", base + "<!-- a note\n", None, None),
        # Unnumbered pages (SE-31): a divider marked by its PDF index, in page map order.
        ("unnumbered-malformed", "marker", "<!-- page idx 09 -->\n\nCHAPTER I\n\n" + base,
         None, None),
        ("unnumbered-missing", "page", base, ["idx 9", "1", "2"], None),
        ("page-map-order", "page", sub("<!-- page 2 -->",
                                       "<!-- page idx 9 -->\n\nCHAPTER I\n\n<!-- page 2 -->"),
         ["idx 9", "1", "2"], None),
        ("unnumbered-heading", "changed", "<!-- page idx 9 -->\n\nCHAPTER V\n\n" + base,
         ["idx 9", "1", "2"], None),
    ]
    readings["idx 9"] = synthetic_reading(["CHAPTER I"])
    # page-order names the page before it.
    found = parse_pages("".join(f"<!-- page {n} -->\n" for n in (1, 3, 2)))[1]
    if [(x["page"], x["detail"]) for x in found] != [("2", "marker out of order, after p. 3")]:
        sys.exit(f"self-check: a page out of order gave {found}")
    # Two numbered pages swapped are one finding (SE-36), and it does not hide an unnumbered
    # page that is out of the page map's order as well.
    swapped = f"<!-- page 2 -->\n\n{master2}\n\n<!-- page 1 -->\n\n{master1}\n"
    for text, want in ((swapped, ["1"]),
                       (swapped + "\n<!-- page idx 9 -->\n\nCHAPTER I\n", ["1", "idx 9"])):
        res = check_text(text, ["idx 9", "1", "2"], readings, empty)
        got = [x["page"] for x in res["fails"] if "order" in x["detail"]]
        if got != want:
            sys.exit(f"self-check: swapped pages were reported on pages {got}, not {want}")
    divider = check_text("<!-- page idx 9 -->\n\nCHAPTER I\n\n" + base, ["idx 9", "1", "2"],
                         readings, empty)
    if divider["fails"] or "idx 9" not in divider["pages"]:
        sys.exit(f"self-check: a marked divider page failed: {divider['fails']}")
    # Each settler is accepted; an unknown one fails (case ledger-by).
    for by in ("blind judge", "person", "agent"):
        if load_ledger_data({"settled": [{**SETTLED_OK, "by": by}]}):
            sys.exit(f"self-check: a settled entry by {by!r} was refused")
    for case, tag, text, expected, ledger in cases:
        if ledger == "kept-invalid":
            found = load_ledger_data({"kept": [{"page": "1", "master": "x"}]})
        elif ledger == "invalid":
            found = load_ledger_data({"settled": [{"page": "1", "master": "a", "reading": "b",
                                                   "before": "", "after": "", "scan": "reading",
                                                   "by": "blind judge", "evidence": "x",
                                                   "reason": "x"}]})
        elif ledger == "by-unknown":
            found = load_ledger_data({"settled": [{**SETTLED_OK, "by": "x"}]})
        elif ledger == "by-list":  # not a string: a ledger FAIL naming the entry, no crash
            found = load_ledger_data({"settled": [{**SETTLED_OK, "by": ["agent"]}]})
        else:
            try:
                found = check_text(text, expected or ["1", "2"], readings,
                                   ledger or empty)["fails"]
            except Exception as err:  # a missing guard can also show up as a crash
                sys.exit(f"self-check: case '{case}' crashed instead of failing cleanly: {err!r}")
        types = {f["type"] for f in found}
        if tag not in types:
            brief = [(f["type"], f.get("detail") or f.get("master")) for f in found]
            sys.exit(f"self-check: case '{case}' was accepted (failures: {brief})")
        # A content case on a short synthetic page may also move the page count; nothing else.
        allowed = {tag, "count"} if tag in ("changed", "extra", "missing", "line") else {tag}
        if case in ("count", "comment-unclosed"):  # the stray text also counts as extra
            allowed = {tag, "count", "extra"}
        if types - allowed:
            sys.exit(f"self-check: case '{case}' tripped another guard too: {types}")
    # The soft hyphen: "develop-" / "ment" in the reading matches "development" for free, and
    # the master may also keep a real compound's hyphen there.
    hy = check_text(sub("development", "develop-ment"), ["1", "2"], readings, empty)
    if hy["fails"]:
        sys.exit(f"self-check: a line-end hyphen kept in the master failed: {hy['fails']}")
    # settled: a ledger entry suppresses exactly its pinned window, and a nearby edit reopens it.
    broken = sub("versatile", "versatlle")
    w = check_text(broken, ["1", "2"], readings, empty)["windows"][0]
    entry = {"page": "1", "master": w["master"], "reading": w["reading"], "before": w["before"],
             "after": w["after"], "scan": "master", "by": "blind judge", "evidence": "t", "reason": "t"}
    led = {"settled": [entry], "kept": []}
    if check_text(broken, ["1", "2"], readings, led)["fails"]:
        sys.exit("self-check: case 'settled' (a pinned entry) did not settle its window")
    moved = sub("a versatlle procedure", "an versatlle procedure", broken)
    if not check_text(moved, ["1", "2"], readings, led)["fails"]:
        sys.exit("self-check: case 'settled' (an edit in the pinned context) stayed settled")
    # judge-first: an agent's entry whose crop the judge never read fails (SE-65); one with no
    # crop, or settled by the judge or a person, does not.
    agent, none_read = {**entry, "by": "agent"}, {"readings": {}}
    crop = crop_id(w)
    why = f"settled by an agent, but the judge has not read its crop {crop}"
    for e, c, judge, want in ((agent, crop, none_read, why), (entry, crop, none_read, None),
                              ({**entry, "by": "person"}, crop, none_read, None),
                              (agent, None, none_read, None), (agent, crop, None, None),
                              (agent, crop, {"readings": {crop: {"lines": ["x"]}}}, None)):
        if unread(e, c, judge) != want:
            sys.exit(f"self-check: case 'judge-first' gave {unread(e, c, judge)!r}, not {want!r}")
    if check_text(broken, ["1", "2"], readings, {"settled": [agent], "kept": []})["fails"]:
        sys.exit("self-check: case 'judge-first' (no judge given) failed an agent's entry")
    for judge, want in ((none_read, [{"page": "1", "type": "ledger", "line": w["line"],
                                      "detail": f"master 'versatlle': {why}"}]),
                        ({"readings": {crop: {"lines": ["x"]}}}, [])):
        got = check_text(broken, ["1", "2"], readings, {"settled": [agent], "kept": []},
                         judge=judge)["fails"]
        if [dict(f) for f in got] != want:
            sys.exit(f"self-check: case 'judge-first' gave {got}, not {want}")
    # check: the command reads the judge file it is given, and each malformed ledger entry fails.
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "chapter.md").write_text(broken, encoding="utf-8")
        for label, reading in readings.items():
            (tmp / f"{stem(label)}.json").write_text(json.dumps(reading), encoding="utf-8")
        for name, by, read, want in (("read", "agent", {crop: {"lines": ["x"]}}, 0),
                                     ("unread", "agent", {}, 1), ("bad-ledger", "x", {}, 1)):
            (tmp / "ledger.json").write_text(
                json.dumps({"settled": [{**entry, "by": by}], "kept": []}), encoding="utf-8")
            (tmp / "judge.json").write_text(json.dumps({"readings": read}), encoding="utf-8")
            args = build_parser().parse_args(
                ["check", str(tmp / "chapter.md"), "--pages", "1,2", "--readings", str(tmp),
                 "--ledger", str(tmp / "ledger.json"), "--judge", str(tmp / "judge.json")])
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = cmd_check(args)
            text = {"read": "1 settled in the ledger, 0 FAIL", "unread": why,
                    "bad-ledger": "'x'"}[name]
            if code != want or text not in out.getvalue():
                sys.exit(f"self-check: case 'check-{name}' gave {code}, {out.getvalue()!r}")
    # judge-master: the judge settles only on an exact match with the master.
    w2 = {**w, "reading_obj": readings["1"]}
    cid = crop_id(w2)
    for lines, want in ((["versatlle"], "master"), (["versatile"], "reading"),
                        (["versatiie"], "split")):
        got, _ = verdict(w2, {"readings": {cid: {"lines": lines}}})
        if got != want:
            sys.exit(f"self-check: case 'judge-master' read {lines} as {got}, not {want}")
    # judge-exact: the judge copies the hyphen of a joined compound, so it sides with the reading.
    w3 = {**w2, "master": "largepanel", "reading": "large-panel"}
    got, _ = verdict(w3, {"readings": {crop_id(w3): {"lines": ["large-", "panel"]}}})
    if got != "reading":
        sys.exit(f"self-check: case 'judge-exact' settled as {got}, not reading")
    # compound: "large-panel" is printed inside a line, so at a line end it keeps its hyphen;
    # "develop-" / "ment" is only a broken word, joined for free.
    lines4 = ["Walls of the large-panel type are common, and the large-",
              "panel system is studied here for its further develop-", "ment in later years."]
    master4 = ("Walls of the large-panel type are common, and the large-panel system is studied "
               "here for its further development in later years.")
    for old, new, want in (("", "", 0), ("the large-panel system", "the largepanel system", 1)):
        got = check_text(f"<!-- page 4 -->\n\n{master4.replace(old, new)}\n", ["4"],
                         {"4": synthetic_reading(lines4)}, empty)["fails"]
        if len(got) != want or (want and got[0]["master"] != "largepanel"):
            sys.exit(f"self-check: case 'compound' ({new or 'unchanged'}) gave {got}")
    # A compound may hold a number in either word: "4-node", "type-a2".
    for word in ("4-node", "type-a2"):
        first, last = word.split("-")
        page = synthetic_reading([f"The {word} element is used here, and the {first}-",
                                  f"{last} element is used there."])
        for joined, want in ((word, []), (first + last, [first + last])):
            text = (f"<!-- page 4 -->\n\nThe {word} element is used here, and the {joined} "
                    "element is used there.\n")
            got = [f["master"] for f in check_text(text, ["4"], {"4": page}, empty)["fails"]]
            if got != want:
                sys.exit(f"self-check: case 'compound' ({joined}) gave {got}, not {want}")
    if compounds({"1": synthetic_reading(["a large-panel wall", "and x-y-z here"]),
                  "2": synthetic_reading(["one-way slabs"])}) != {
            ("large", "panel"), ("x", "y"), ("y", "z"), ("one", "way")}:
        sys.exit("self-check: compounds() is wrong")
    # A hyphen may be dropped after one letter ("x-") but not when it is a dash on its own line.
    for lines, want in ((["along the x-", "axis"], [True]), (["-", "axis"], [False])):
        got = [soft for ch, _li, _w, soft in reading_glyphs(synthetic_reading(lines)) if ch == "-"]
        if got != want:
            sys.exit(f"self-check: the line-end hyphen of {lines[0]!r} is free: {got}")
    if page_alignment("the x-axis", 0, synthetic_reading(["the x-", "axis"]))[1][4][3] is not True:
        sys.exit("self-check: page_alignment frees no hyphen without known compounds")
    for texts, want in ((["(1)"], True), (["( a )"], True), (["(", "1)"], True), (["(12)"], False),
                        (["1"], False)):
        if is_list_mark([{"text": t} for t in texts]) != want:
            sys.exit(f"self-check: is_list_mark is wrong on {texts}")
    if not soft_equal("development", ["develop-", "ment"]) or soft_equal("develop", ["devel"]):
        sys.exit("self-check: soft_equal is wrong")
    # Scripts of a displayed equation: a page with two equations, read with one extra line
    # that the master does not have. A stray script is absorbed into the equation; each other
    # line is prose the master dropped, so it must fail. Each case trips one script- guard.
    master3 = ("We now write the equations\n\n$$[A] = [B] + [C] \\tag{2.1}$$\n\n"
               "$$[D] = [E] \\tag{2.2}$$\n\nwhich ends the set.")

    def page3(extra):
        rows = [("We now write the equations", [30, 100, 810, 140]),
                ("[A]=[B]+[C] (2.1)", [300, 200, 1500, 240])] + extra + [
                ("[D]=[E] (2.2)", [300, 300, 1200, 340]),
                ("which ends the set.", [30, 400, 600, 440])]
        lines = []
        for text, box in rows:
            words, step = [], (box[2] - box[0]) / len(text)
            for m in re.finditer(r"\S+", text):
                words.append([m.group(0), [int(box[0] + m.start() * step), box[1],
                                           int(box[0] + m.end() * step), box[3]]])
            lines.append([{"text": text, "score": 1.0, "box": box, "words": words}])
        return {"3": {**synthetic_reading([]), "lines": lines}}
    sub_line = ("1", [600, 244, 780, 258])
    script_cases = [  # (case, extra reading lines, must it fail?)
        ("script-absorbed", [sub_line], False),
        ("script-word", [("and", [330, 252, 420, 272])], True),
        # "1)" here aligns with the end of the tag (2.1), "(3)" with no tag.
        *[("script-word", [(word, [330, 252, 420, 272])], True)
          for word in "or for in of to is as by if on at so but nor ie eg".split()],
        ("script-tag", [("(1)", [330, 252, 420, 272])], True),
        ("script-marker", [("( 3 )", [330, 252, 420, 272])], True),
        ("script-inside", [("xy;", [30, 252, 120, 272])], True),
        ("script-short", [("the following results hold", [330, 252, 1110, 272])], True),
        ("script-no-cascade", [sub_line, ("zz", [700, 262, 760, 276])], True),
    ]
    for case, extra, must_fail in script_cases:
        found = check_text(f"<!-- page 3 -->\n\n{master3}\n", ["3"], page3(extra),
                           empty)["fails"]
        flagged = any(f["type"] in ("missing", "line") for f in found)
        if flagged != must_fail:
            sys.exit(f"self-check: case '{case}' was {'accepted' if must_fail else 'flagged'}"
                     f" ({[(f['type'], f.get('reading')) for f in found]})")
    region_cases()
    list_cases()
    # exit: a FAIL exits 1, a clean result 0.
    for res, want in ((check_text(broken, ["1", "2"], readings, empty), 1), (clean, 0)):
        with contextlib.redirect_stdout(io.StringIO()):
            code = report("t", res)
        if code != want:
            sys.exit(f"self-check: case 'exit' exited {code}, not {want}")


def boxed_reading(rows, pdf_index=0):
    """A reading with one line per (text, [x0, y0, x1, y1]) row, words spread over the box."""
    lines = []
    for text, box in rows:
        words, step = [], (box[2] - box[0]) / len(text)
        for m in re.finditer(r"\S+", text):
            words.append([m.group(0), [int(box[0] + m.start() * step), box[1],
                                       int(box[0] + m.end() * step), box[3]]])
        lines.append([{"text": text, "score": 1.0, "box": box, "words": words}])
    return {**synthetic_reading([], pdf_index), "lines": lines}


# A synthetic page with prose, a table and a figure, for the self-test (SE-30). The table's
# crop is y 250 to 700 on the page, the figure's y 900 to 1500.
REGION_MASTER = ("Prose above the table here.\n\nTABLE 1.1  SMALL\n\n| a | b |\n|---|---|\n"
                 "| 1.5 | 2.5 |\n\nProse below the table here.\n\n![F](../figures/fig-1-1.png)\n\n"
                 "FIG. 1.1  A SKETCH\n")
REGION_ROWS = [("Prose above the table here.", [30, 100, 840, 140]),
               ("TABLE 1.1 SMALL", [300, 300, 750, 340]), ("a b", [300, 400, 390, 440]),
               ("1.5 2.5", [300, 500, 510, 540]), ("Prose below the table here.", [30, 750, 840, 790]),
               ("XL", [400, 1000, 460, 1040]), ("FIG. 1.1 A SKETCH", [300, 1300, 810, 1340])]
REGIONS = {"crops": {"table-1-1": (0, 0, 250, 2500, 700), "fig-1-1": (0, 0, 900, 2500, 1500)},
           "models": {}}


def region_cases():
    """Tables and figures are left out of both sides, and nothing else is (SE-30)."""
    empty = {"settled": [], "kept": []}

    def run(master=REGION_MASTER, rows=REGION_ROWS, regions=REGIONS):
        return check_text(f"<!-- page 4 -->\n\n{master}", ["4"], {"4": boxed_reading(rows)},
                          empty, regions)

    def edit(old, new):
        if REGION_MASTER.count(old) != 1:
            sys.exit(f"self-check: bad region case text {old!r}")
        return REGION_MASTER.replace(old, new)
    clean = run()
    if clean["fails"] or clean["windows"]:
        sys.exit(f"self-check: the page with a table and a figure failed: {clean['fails']}")
    # model-link: a model-drawing link goes in the table's label cell after " — ", beside the
    # table's own links, and the prose check leaves the whole pipe table out, link included
    # (SE-37, the 2026-12-10 Decision in the notes file).
    linked = run(edit("| 1.5 | 2.5 |", "| 1.5 — [data](x.json) · [svg](x.svg) | 2.5 |"))
    if linked["fails"] or linked["windows"]:
        sys.exit(f"self-check: case 'model-link': a label-cell link failed: {linked['fails']}")
    # table-continued: a part continued on another page is left out by its own caption,
    # `TABLE 1.1 (continued)`, and its own crop table-1-1-continued; table-1-1 is not its crop.
    cont_master = edit("TABLE 1.1  SMALL\n", "TABLE 1.1 (continued)\n")
    cont_regions = {**REGIONS, "crops": {"table-1-1-continued": REGIONS["crops"]["table-1-1"],
                                         "fig-1-1": REGIONS["crops"]["fig-1-1"]}}
    cont = run(cont_master, regions=cont_regions)
    if cont["fails"] or cont["windows"]:
        sys.exit(f"self-check: case 'table-continued': the continued part failed: {cont['fails']}")
    # table-unclaimed names a continued crop by its own caption, `TABLE 1.1 (continued)`.
    gone = run(edit("TABLE 1.1  SMALL\n\n| a | b |\n|---|---|\n| 1.5 | 2.5 |\n\n", ""),
               rows=[r for r in REGION_ROWS if r[1][1] < 250 or r[1][1] > 700],
               regions=cont_regions)
    if not any("no TABLE 1.1 (continued) caption" in f.get("detail", "") for f in gone["fails"]):
        sys.exit(f"self-check: case 'table-unclaimed-continued': {gone['fails']}")
    for key, name in (("4.6", "table-4-6"), ("4.6 (continued)", "table-4-6-continued"),
                      ("A.1", "table-a-1"), ("A.1 (continued)", "table-a-1-continued")):
        if table_crop(key) != name or crop_key(name) != key:
            sys.exit(f"self-check: case 'table-key': {key!r} and {name!r} do not round-trip")
    keys = [table_key(m) for m in TABLE_CAPTION.finditer(
        "TABLE 4.6  FREQUENCIES (continued)\nTABLE 4.6 (continued)\nTABLE 4.6 (CONTINUED)\n")]
    if keys != ["4.6", "4.6 (continued)", "4.6"]:
        sys.exit(f"self-check: case 'table-key': only a caption that is just `TABLE n.n "
                 f"(continued)` is a continued part: {keys}")
    keys = [table_key(m) for m in TABLE_CAPTION.finditer(
        "Table 5.3  FORCES\nTable 4.3 contains values.\nTable 4.3\nTABLE 4.4 X\n")]
    if keys != ["5.3", "4.4"]:
        sys.exit(f"self-check: case 'table-mixed-case': a mixed-case caption needs two spaces "
                 f"after its number, and a prose line opening `Table n.n` is not one: {keys}")
    other_page = {**REGIONS, "crops": {**REGIONS["crops"], "table-1-1": (5, 0, 250, 2500, 700)}}
    cases = [  # (case, the FAIL types it may produce, the result)
        ("region-dropped-prose", {"line", "missing", "count"},
         run(edit("Prose below the table here.\n\n", ""))),
        ("region-duplicated", {"extra", "count"},
         run(edit("| 1.5 | 2.5 |\n", "| 1.5 | 2.5 |\n\n1.5 2.5\n"))),
        # A word whose box is only partly inside the table's crop is prose, still compared.
        ("table-reading-inside", {"missing", "count"},
         run(rows=REGION_ROWS + [("Note", [300, 680, 420, 720])])),
        ("figure-caption", {"line", "missing", "count"}, run(edit("FIG. 1.1  A SKETCH\n", ""))),
        ("region-missing", {"region"}, run(regions={**REGIONS, "crops": {
            "fig-1-1": REGIONS["crops"]["fig-1-1"]}})),
        ("region-page", {"region"}, run(regions=other_page)),
        ("table-caption", {"region"}, run(edit("TABLE 1.1  SMALL\n\n", ""))),
        # A caption below the table, or above another table first, does not claim it.
        ("table-caption-below", {"region"}, run(edit(
            "TABLE 1.1  SMALL\n\n| a | b |\n|---|---|\n| 1.5 | 2.5 |\n",
            "| a | b |\n|---|---|\n| 1.5 | 2.5 |\n\nTABLE 1.1  SMALL\n"))),
        ("image-crop", {"region"}, run(edit("fig-1-1.png", "fig-9-9.png"))),
        # model-previews: a second table of preview images, with no TABLE caption of its own,
        # is a pipe table with no caption above it, whatever the captioned table above it.
        ("model-previews", {"region"}, run(REGION_MASTER
                                           + "\n| ![e1](../elements/e1.preview.png) |\n|---|\n")),
        # A table crop is left out only by its caption and pipe table. The caption and rows
        # deleted with an image link to the table's crop kept must fail; so must the image link
        # beside an intact table; and a table crop on the page that nothing claims, even where
        # RapidOCR read nothing inside it.
        ("image-table-repro", {"region"}, run(edit(
            "TABLE 1.1  SMALL\n\n| a | b |\n|---|---|\n| 1.5 | 2.5 |\n",
            "![T](../figures/table-1-1.png)\n"))),
        ("image-table", {"region"}, run(edit("TABLE 1.1  SMALL\n",
                                             "![T](../figures/table-1-1.png)\n\nTABLE 1.1  SMALL\n"))),
        # A pipe table with no caption fails even on a page with no table crop to miss.
        ("table-caption-alone", {"region"}, run(
            edit("TABLE 1.1  SMALL\n\n", ""),
            rows=[r for r in REGION_ROWS if r[1][1] < 250 or r[1][1] > 700],
            regions={**REGIONS, "crops": {"fig-1-1": REGIONS["crops"]["fig-1-1"]}})),
        ("table-continued-crop", {"region"}, run(edit("TABLE 1.1  SMALL\n",
                                                      "TABLE 1.1 (continued)\n"))),
        ("table-unclaimed", {"region"}, run(
            edit("TABLE 1.1  SMALL\n\n| a | b |\n|---|---|\n| 1.5 | 2.5 |\n\n", ""),
            rows=[r for r in REGION_ROWS if r[1][1] < 250 or r[1][1] > 700])),
    ]
    for case, allowed, res in cases:
        types = {f["type"] for f in res["fails"]}
        if not types or not types <= allowed | {"changed", "extra", "missing", "line", "count"}:
            sys.exit(f"self-check: case '{case}' gave {types or 'no FAIL'}")
        if not types & (allowed - {"count"}):
            sys.exit(f"self-check: case '{case}' did not trip its own guard: {types}")
    # count-settled: specks the ledger settles do not count as printed text, so a page with
    # little prose passes once they are settled; unsettled, the same specks still fail.
    specks = REGION_ROWS + [("d97.43 x9q", [2000, 40, 2330, 80])]
    page = f"<!-- page 4 -->\n\n{REGION_MASTER}"
    raw = check_text(page, ["4"], {"4": boxed_reading(specks)}, empty, REGIONS)
    if "count" not in {f["type"] for f in raw["fails"]}:
        sys.exit("self-check: case 'count-settled' needs the specks to trip the count first")
    w = raw["windows"][0]
    led = {"settled": [{"page": "4", "master": w["master"], "reading": w["reading"],
                        "before": w["before"], "after": w["after"], "scan": "master", "by": "blind judge",
                        "evidence": "t", "reason": "t"}], "kept": []}
    if check_text(page, ["4"], {"4": boxed_reading(specks)}, led, REGIONS)["fails"]:
        sys.exit("self-check: case 'count-settled': settled specks still failed the count")


# A synthetic list of tables (SE-32): its heading, its table, and a reading with leader dots,
# both as words of their own and on the end of the word before a page number.
LIST_MASTER_SYN = ("## LIST OF TABLES\n\n| NUMBER | DESCRIPTION | PAGE |\n|---|---|---|\n"
                   "| 3.1 | Growth patterns | 60 |\n| 3.2 | Level One elements | 61 |\n")
LIST_ROWS = [("LIST OF TABLES", [600, 100, 1020, 140]),
             ("NUMBER DESCRIPTION PAGE", [150, 200, 1950, 240]),
             ("3.1 Growth patterns . . . . 60", [150, 300, 1950, 340]),
             ("3.2 Level One elements.... 61", [150, 400, 1950, 440])]
NO_REGIONS = {"crops": {}, "models": {}}


def list_cases():
    """A list of tables is prose, not a table, and only inside its section (SE-32)."""
    empty = {"settled": [], "kept": []}
    divider = synthetic_reading(["CHAPTER I"])

    def run(master=LIST_MASTER_SYN, after=""):
        pages = ["viii"] + (["idx 9"] if after else [])
        readings = {"viii": boxed_reading(LIST_ROWS), "idx 9": divider}
        return check_text(f"<!-- page viii -->\n\n{master}" + after, pages, readings, empty,
                          NO_REGIONS)

    def edit(old, new):
        if LIST_MASTER_SYN.count(old) != 1:
            sys.exit(f"self-check: bad list case text {old!r}")
        return LIST_MASTER_SYN.replace(old, new)
    # list-prose and list-leader: the list is compared as prose, pipes and leader dots aside.
    clean = run()
    if clean["fails"] or clean["windows"]:
        sys.exit(f"self-check: case 'list-clean' failed: {clean['fails'] or clean['windows']}")
    entries, spans, _ = list_sections(LIST_MASTER_SYN)
    if [(e["kind"], e["number"], e["page"]) for e in entries] != [("TABLE", "3.1", "60"),
                                                                  ("TABLE", "3.2", "61")]:
        sys.exit(f"self-check: case 'list-entries' read {entries}")
    # The section ends at the next unnumbered page's marker: a divider after it is not stray.
    if run(after="<!-- page idx 9 -->\n\nCHAPTER I\n")["fails"]:
        sys.exit("self-check: case 'list-end' read the next divider as part of the list")
    cases = [  # (case, the result): each must fail with a `list` FAIL
        ("list-outside", run(edit("## LIST OF TABLES", "LIST OF TABLES"))),
        ("list-header", run(edit("| NUMBER |", "| NO. |").replace("DESCRIPTION", "TITLE"))),
        # The header is exactly the printed one for its list: NUMBER for tables, FIGURE for
        # figures; any other first cell fails, even with DESCRIPTION and PAGE after it.
        ("list-header-no", run(edit("| NUMBER |", "| NO. |"))),
        ("list-header-x", run(edit("| NUMBER |", "| x |"))),
        ("list-header-figures", run(edit("LIST OF TABLES", "LIST OF FIGURES"))),
        ("list-header-tables", run(edit("| NUMBER |", "| FIGURE |"))),
        ("list-delimiter", run(edit("|---|---|---|", "|---|---|"))),
        ("list-row", run(edit("| 3.1 |", "| TABLE 3.1 |"))),
        ("list-row-page", run(edit("| 60 |", "| lx |"))),
        ("list-stray", run(LIST_MASTER_SYN + "\n3.3 Joint forces 62\n")),
        ("list-twice", run(edit("| 3.2 |", "| 3.1 |"))),
        # A real caption and table typed into a list section is not a list entry: it fails.
        ("list-caption", run(LIST_MASTER_SYN + "\nTABLE 3.3  JOINTS\n\n| a | b |\n|---|---|\n")),
    ]
    for case, res in cases:
        types = {f["type"] for f in res["fails"]}
        if "list" not in types:
            sys.exit(f"self-check: case '{case}' did not fail as a list: {types or 'no FAIL'}")
        if types - {"list", "region", "changed", "extra", "missing", "line", "count"}:
            sys.exit(f"self-check: case '{case}' tripped another guard too: {types}")
    # Leader dots typed into the master still fail: only the reading's leader is left out.
    dots = {f["type"] for f in run(edit("| Growth patterns |", "| Growth patterns . . |"))["fails"]}
    if "extra" not in dots:
        sys.exit(f"self-check: case 'list-leader-master' was accepted: {dots}")
    # judge-merge on a chapter file: it takes the file and --section or --pages, like settle,
    # and stores the readings in the judge file that settle then reads.
    import contextlib
    import io
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        res, chap, jf = Path(d) / "r.json", Path(d) / "c.md", Path(d) / "j.json"
        res.write_text(json.dumps({"abc": ["word"]}), encoding="utf-8")
        chap.write_text("<!-- page 1 -->\n", encoding="utf-8")
        try:
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                args = build_parser().parse_args(["judge-merge", str(res), str(chap), "--pages",
                                                  "1", "--model", "m", "--judge", str(jf)])
                cmd_judge_merge(args)
            got = json.loads(jf.read_text(encoding="utf-8"))["readings"]["abc"]["lines"]
        except (SystemExit, AttributeError, OSError, KeyError, ValueError) as e:
            got = repr(e)
        if got != ["word"]:
            sys.exit(f"self-check: case 'judge-merge-file' stored no reading: {got}")


def load_ledger_data(data):
    """load_ledger on an in-memory ledger, for the self-test: returns its fails."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "ledger.json"
        p.write_text(json.dumps(data), encoding="utf-8")
        return load_ledger(p)[1]


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--self-test", action="store_true", help="run only the self-test")
    sp = ap.add_subparsers(dest="cmd")
    for name in ("check", "read", "crops", "settle", "judge-merge"):
        p = sp.add_parser(name)
        if name == "judge-merge":
            p.add_argument("results", help="JSON {crop id: [lines]} from a judge run")
            p.add_argument("--model", required=True)
        if name != "read":
            p.add_argument("file", nargs="?", help="the chapter file (the master)")
        p.add_argument("--reference", action="store_true",
                       help="use the five reference pages and tests/prose/")
        p.add_argument("--section", help="the page map section the file holds")
        p.add_argument("--pages", help="the printed pages the file holds, e.g. 11-33 or 2,8")
        p.add_argument("--readings", help="folder of second readings")
        p.add_argument("--ledger", help="the ledger file")
        p.add_argument("--judge", help="the judge readings file")
        if name == "crops":
            p.add_argument("outdir")
            p.add_argument("--plants", action="store_true",
                           help="with --reference, also cut crops for the planted errors")
            p.add_argument("--all", action="store_true",
                           help="every disagreement, settled or not, read before or not")
        if name == "check":
            p.add_argument("-v", "--verbose", action="store_true")
        if name == "read":
            p.add_argument("--band", action="append", metavar="PAGE:X0,Y0,X1,Y1",
                           help="also read this region of the page on its own, for a line the "
                                "full-page read missed (300 DPI pixels; repeatable)")
            p.add_argument("--reread", action="append", metavar="PAGE:X0,Y0,X1,Y1",
                           help="read this region on its own in place of the full-page read's "
                                "segments there, for a line it got in part (same units)")
    sp.add_parser("fixtures")
    return ap


def main(argv):
    args = build_parser().parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    self_check()
    if args.self_test or not args.cmd:
        print("self-test passed")
        return 0
    if args.cmd == "check":
        return cmd_check(args)
    return {"read": cmd_read, "crops": cmd_crops, "settle": cmd_settle,
            "judge-merge": cmd_judge_merge, "fixtures": cmd_fixtures}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
