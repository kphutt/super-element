"""
validate.py - phase 4 of the validation system (SE-5): one command that runs every check over
every chapter file under thesis/, every crop under figures/ and every model under elements/.

    python tools/validate.py                 # the whole tree; exit 1 on any FAIL, 2 without the scan
    python tools/validate.py --complete      # also FAIL every chapter not written yet, or legacy
    python tools/validate.py fixtures        # the acceptance test: verified pass, broken fail
    python tools/validate.py fixtures --only prose:S2   # one fixture case, with its own exit code
    python tools/validate.py --self-test     # needs no scan

Needs source/Peter-Thesis.pdf (python tools/fetch_scan.py) and the wheels in
tools/requirements.txt, because the diagrams and crops are measured from the scan by
tools/measure.py. The text checks read only committed files. Every run starts with the
self-test, which needs only the standard library. Design:
docs/design/thesis-digitization/validation.md, phase 4.

What it covers. The chapter files are the ones the table in ROADMAP.md lists, paired in order
with the sections of source/page-map.json; the two must agree on every file's first and last
printed page, or the run fails. Each chapter file must hold every page of its section, the cover
and dividers included (marked `<!-- page idx N -->`); a page of a kind no marker rule covers fails.
A chapter file not written yet is listed as PENDING; one in LEGACY (written before the page
markers existed) is listed as LEGACY, pinned to its exact bytes, so any edit to it fails until
it is converted and its entry removed. `--complete` turns both into FAILs: that is the run the
whole thesis must pass. Per chapter file:

  prose      tools/validate_prose.py against thesis/readings/rapidocr/pNNN.json, with the
             ledger thesis/ledger/<file>.json, which must exist; tables and figures are left
             out of it by their crops' regions on the page (tools/measure.py CROPS)
  equations  tools/validate_equations.py: every formula against thesis/readings/equations.json
             (which must exist when the file has a formula), the ledger
             thesis/ledger/<file>.equations.json (likewise), and the cross-references and
             restatements across every checked chapter file
  tables     tools/validate_tables.py for every "TABLE n.n" caption: the crop
             figures/table-n-n.png must exist, its reading thesis/readings/tables/table-n-n.json,
             and the ledger thesis/ledger/<file>.tables.json; a pipe table no caption claims fails
  listing    tools/validate_listing.py for the program listing: each page of kind
             `rotated_listing` holds two code blocks, opened ```fortran 265L and ```fortran 265R
             after its two half pages, and nothing else; a page marked `printout` (printer output
             scanned upright, in Appendix C) holds one, opened ```text 258 after the page, beside
             its image link and its other text. They are checked against the scan, the
             readings thesis/readings/listing/265L.txt and the ledger
             thesis/ledger/<file>.listing.json, which must exist. Every other check sees them blank
  content    any other code block or raw HTML fails (no check reads them), and so does an image
             link to a file that is not under figures/ or elements/
  lists      each entry of the front matter's lists of tables and figures (SE-32): its page must
             be a printed page in the section its number names, the page of its crop in
             tools/measure.py CROPS, and the page of its caption in any checked chapter file; an
             entry whose chapter is checked needs that caption, and one whose chapter is not
             written yet, with no crop, is a NOTE (a FAIL under --complete)
And over the tree: tools/measure.py's checks of every crop and model; any file in thesis/,
figures/ or elements/ that no check reads fails.

Every mismatch is one line, `FAIL <path> <where> [<type> ...] <what differs>`.
"""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vp = _load("validate_prose")
ve = _load("validate_equations")
vt = _load("validate_tables")

# Chapter files written before the page markers existed, each pinned to the SHA-256 of its
# bytes (LF line endings). Not checked; listed as LEGACY, and a FAIL under --complete. Editing
# the file breaks the pin and fails the run: the PR that converts it removes its entry.
LEGACY = {}
DIAGRAM_PLANTS = ROOT / "tests" / "diagrams" / "plants.json"
TABLE_SAMPLE = ROOT / "docs" / "conversion-sample.md"

NAME = re.compile(r"[0-9]{2}-[a-z0-9-]+\.md")
NAME_RANGE = re.compile(r"([0-9]{2})…([0-9]{2})-([a-z0-9-]+)-([a-z])–([a-z])\.md")
FENCE = re.compile(r"(?m)^[ \t]*(```|~~~)")
HALF_BLOCK = re.compile(r"(?ms)^```(fortran|text) ([1-9][0-9]*[LR]?)\n(.*?)^```$")
# Raw HTML, by the shapes of CommonMark 0.31 sections 4.6 and 6.6: an open or closing tag (`<`
# or `</`, an ASCII letter, then letters, digits or `-`, then whitespace, `/`, `>` or the end;
# at a line start neither needs a `>` to be HTML), a comment `<!--`, a processing instruction
# `<?`, and a declaration `<!` and a letter, or CDATA. Any element name counts, so `<word>` and
# `<canvas>` fail. `x < y` (a space after `<`) and an autolink `<https://...>` (a colon after
# the scheme) have none of these shapes. The page markers are the one comment allowed, and code
# spans and `$...$` are left out first, each only within its block, since neither crosses a
# blank line.
HTML_RAW = re.compile(r"</?[A-Za-z][A-Za-z0-9-]*(?=[\s/>]|\Z)"
                      r"|<!--|<\?|<![A-Za-z]|<!\[CDATA\[")
# Read left to right: an escaped character opens nothing, group 1 is a code span or a formula,
# and a run of ticks with no partner is passed over whole. In a code span a backslash is an
# ordinary character; in a formula `\$` does not close it.
CODE_SPAN = re.compile(r"\\.|((`+)(?!`).+?(?<!`)\2(?!`))|`+", re.S)
MATHS = re.compile(r"\\.|(\$\$(?:\\.|[^\\])+?\$\$|\$(?:\\.|[^\\])+?\$)", re.S)
BLOCK_BREAK = re.compile(r"\n[ \t]*\n")
IMAGE = vp.IMAGE          # one definition each, shared with the prose check, which leaves
PIPE_LINE = vp.PIPE_LINE  # out of its comparison every table and image these find
READING_DIR = ("readings", "rapidocr")
TABLE_READING_DIR = ("readings", "tables")
LISTING_READING_DIR = ("readings", "listing")


class ScanMissing(Exception):
    """The scan is not there, so the diagrams and crops cannot be checked."""


class Tree:
    """Where everything lives; the self-test points one at a temporary folder."""

    def __init__(self, root):
        self.root = Path(root)
        self.roadmap = self.root / "ROADMAP.md"
        self.page_map = self.root / "source" / "page-map.json"
        self.thesis = self.root / "thesis"
        self.figures = self.root / "figures"
        self.elements = self.root / "elements"

    def rel(self, path):
        return Path(path).resolve().relative_to(self.root.resolve()).as_posix()


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


# ----------------------------------------------------------------------------
# Coverage: which chapter files, and which pages each must hold
# ----------------------------------------------------------------------------
def roadmap_rows(text):
    """[(file names, first page, last page)] from ROADMAP.md's chapter table, plus [FAIL]."""
    rows, fails = [], []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.lstrip().startswith("|") or len(cells) != 3 or "`" not in cells[0]:
            continue
        names = []
        for tok in re.findall(r"`([^`]+)`", cells[0]):
            m = NAME_RANGE.fullmatch(tok)
            if m:
                n0, n1, stem, l0, l1 = m.groups()
                nums, lets = range(int(n0), int(n1) + 1), range(ord(l0), ord(l1) + 1)
                if len(nums) != len(lets):  # guard: roadmap-range
                    fails.append(f"FAIL ROADMAP.md [coverage] {tok!r}: {len(nums)} numbers but "
                                 f"{len(lets)} letters")
                names += [f"{n:02d}-{stem}-{chr(c)}.md" for n, c in zip(nums, lets)]
            elif not NAME.fullmatch(tok):  # guard: roadmap-name
                fails.append(f"FAIL ROADMAP.md [coverage] {tok!r} is not a chapter file name "
                             "(NN-name.md)")
            else:
                names.append(tok)
        span = re.split(r"\s*[–-]\s*", cells[2])
        if len(span) != 2:  # guard: roadmap-span
            fails.append(f"FAIL ROADMAP.md [coverage] {cells[2]!r} is not a page range")
            continue
        rows.append((names, span[0], span[1]))
    if not rows:  # guard: roadmap-empty
        fails.append("FAIL ROADMAP.md [coverage] no chapter table found")
    return rows, fails


def coverage(tree):
    """([(file name, section, [printed pages])], {page: section}, [FAIL]).

    Pairs ROADMAP.md's files, in order, with the page map's sections, in order, and fails
    unless both name the same first and last printed page for every row."""
    fails = []
    pmap = json.loads(tree.page_map.read_text(encoding="utf-8"))
    sections = pmap["sections"]
    rows, f = roadmap_rows(tree.roadmap.read_text(encoding="utf-8"))
    fails += f
    files = [n for names, *_ in rows for n in names]
    if len(files) != len(sections):  # guard: roadmap-count
        fails.append(f"FAIL ROADMAP.md [coverage] {len(files)} chapter files, but "
                     f"source/page-map.json has {len(sections)} sections")
        return [], {}, fails
    for k, name in enumerate(files):
        if int(name[:2]) != k:  # guard: roadmap-order
            fails.append(f"FAIL ROADMAP.md [coverage] {name} is chapter file {k}, so it "
                         f"should start {k:02d}-")
    k = 0
    for names, first, last in rows:
        if not names:
            continue
        s0, s1 = sections[k], sections[k + len(names) - 1]
        k += len(names)
        last_ok = last == s1["last_printed"] or (last == "end" and k == len(sections))
        if first != s0["first_printed"] or not last_ok:  # guard: roadmap-pages
            fails.append(f"FAIL ROADMAP.md [coverage] {' + '.join(names)}: pp. {first}-{last} in "
                         f"ROADMAP.md, but {s0['section']} to {s1['section']} is pp. "
                         f"{s0['first_printed']}-{s1['last_printed']} in source/page-map.json")
    pages = {}
    for p in pmap["pages"]:
        if p["kind"] not in vp.KINDS:  # guard: page-kind
            fails.append(f"FAIL source/page-map.json [coverage] PDF page {p['index']} is of kind "
                         f"{p['kind']!r}, which no marker rule covers")
            continue
        # Every page is marked, numbered or not: the cover and dividers as `idx N`.
        pages.setdefault(p["section"], []).append(vp.page_label(p))  # guard: unnumbered
    chapters = [(name, s["section"], pages.get(s["section"], []))
                for name, s in zip(files, sections)]
    by_page = {p["printed"]: p["section"] for p in pmap["pages"] if p["printed"]}
    return chapters, by_page, fails


# ----------------------------------------------------------------------------
# The checks, each turning one tool's result into FAIL lines
# ----------------------------------------------------------------------------
def prose_fails(label, text, expected, readings, ledger, judge, ledger_bad=(), regions=None):
    res = vp.check_text(text, expected, readings, ledger, regions, judge)
    return [vp.format_fail(label, f) for f in list(ledger_bad) + res["fails"]], res["notes"]


def equation_fails(label, text, expected, ocr, second, judge, ledger, sections, index,
                   other_pages=()):
    res = ve.check_text(text, expected, ocr, second, judge, ledger, sections, index, other_pages)
    # The page structure (markers, missing pages) is the prose check's to report: it parses
    # the same text against the same pages, so these would only repeat its lines.
    return ([ve.format_fail(label, f) for f in res["fails"] if f["type"] not in ("marker", "page")],
            res["notes"])


def table_fails(label, text, number, reading, ledger, judge):
    res = vt.check_table(text, number, reading, ledger, judge)
    return [vt.format_fail(label, number, f) for f in res["fails"]], res["notes"]


MEASURE_PATH = {"uncropped-figure": "figures", "crop-mismatch": "figures",
                "unmeasured-verified": "elements", "missing-model": "elements"}


def diagram_line(failure, model_ids):
    """One of tools/measure.py's failure strings as a FAIL line. None is ever dropped: a
    string this does not recognise is still a FAIL, against the elements folder."""
    head, _, rest = failure.partition(": ")
    if head in model_ids:
        quantity, _, values = rest.rpartition(": ")
        return f"FAIL elements/{head}.json [diagram {quantity}] {values}"
    if head in MEASURE_PATH:
        m = re.search(r"figures/(\S+?\.png)", rest) or re.match(r"(\S+?)(?:\.json)?\b", rest)
        name = m.group(1) if m else ""
        path = (f"figures/{name}" if MEASURE_PATH[head] == "figures"
                else f"elements/{name}.json" if name else "elements/")
        return f"FAIL {path} [{'crop' if MEASURE_PATH[head] == 'figures' else 'diagram'} {head}] {rest}"
    return f"FAIL elements/ [diagram] {failure}"  # guard: diagram-unknown


def measure_scan(tree):
    """Render and measure the crops once: (measure module, crops, measured)."""
    measure = _load("measure")
    if not measure.PDF.exists():
        raise ScanMissing(measure.PDF)
    import pymupdf
    doc = pymupdf.open(measure.PDF)
    crops = {name: measure.render_crop(name, doc) for name in measure.CROPS}
    measured = {mid: measure.measure(crops[spec["crop"]], spec)
                for mid, spec in measure.SKETCHES.items()}
    return measure, crops, measured


def committed_crops(tree, names):
    """{crop name: the committed PNG as an array, or None when it is missing}."""
    import numpy as np
    from PIL import Image
    out = {}
    for name in names:
        p = tree.figures / f"{name}.png"
        out[name] = np.array(Image.open(p).convert("L")) if p.exists() else None
    return out


def diagram_fails(measure, crops, measured, models, figure_names, committed, regen):
    """regen is measure.load_regen's (generated, committed): a generated file that no longer
    matches tools/digitize.py fails here, as it does under `measure.py --check`."""
    crop_ok = {name: committed.get(name) is not None and committed[name].shape == crop.shape
               and bool((committed[name] == crop).all()) for name, crop in crops.items()}
    result = measure.evaluate(models, measured, figure_names, crop_ok, regen=regen)
    return [diagram_line(f, set(measured)) for f in result["failures"]]


def real_diagrams(tree):
    """The measure check over the tree's figures/ and elements/, as FAIL lines."""
    measure, crops, measured = measure_scan(tree)
    models = {p.stem: json.loads(p.read_text(encoding="utf-8"))
              for p in sorted(tree.elements.glob("*.json"))}
    figure_names = [p.stem for p in sorted(tree.figures.glob("*.png"))]
    lines = diagram_fails(measure, crops, measured, models, figure_names,
                          committed_crops(tree, crops), measure.load_regen(tree.elements))
    n_ver = sum(1 for m in models.values() if m.get("verified"))
    info = (f"elements/: {len(models)} models, {n_ver} marked verified and measured against the "
            f"scan; figures/: {len(figure_names)} crops checked against their page region")
    return lines, info


def listing_pages(tree):
    """{printed page: the names of its code blocks}, in print order: two half pages on a sideways
    page of the program listing, the page itself where the page map marks printer output."""
    pages = json.loads(tree.page_map.read_text(encoding="utf-8"))["pages"]
    return {p["printed"]: [p["printed"] + side for side in "LR"]
            if p["kind"] == "rotated_listing" else [p["printed"]]
            for p in pages if p["kind"] == "rotated_listing" or p.get("printout")}


def language(name):
    """The word that opens a block: the listing is FORTRAN, the other printer output is not."""
    return "fortran" if name[-1] in "LR" else "text"


def split_listing(label, text, pages):
    """(the text with its listing blocks blanked, {name: lines}, [FAIL]).

    pages: listing_pages() for the pages this chapter file must hold. Such a block becomes spaces,
    offsets kept, so no other check reads code as prose, maths or tables. A block that is not one
    its page must hold is left as it is, and content_fails() fails it."""
    halves = {}

    def blank(m):
        word, half = m.group(1, 2)
        if (half not in pages.get(page_of(text, m.start()), ()) or word != language(half)
                or half in halves):  # guard: half-place
            return m.group(0)
        halves[half] = m.group(3).rstrip("\n").split("\n")
        return re.sub(r"[^\n]", " ", m.group(0))
    out = HALF_BLOCK.sub(blank, text)
    want = {name: p for p, names in pages.items() for name in names}
    fails = [f"FAIL {label} p. {p} [listing] no block ```{language(h)} {h} on this page"
             for h, p in want.items() if h not in halves]  # guard: half-missing
    if not fails and list(halves) != list(want):  # guard: half-order
        fails.append(f"FAIL {label} [listing] the half pages are not in print order: L, then R")
    return out, halves, fails


def sideways(listing):
    """The pages of listing_pages() that hold two half pages and nothing else."""
    return {p for p, names in listing.items() if len(names) == 2}


def page_readings(tree, expected, listing):
    """The prose check's second readings. A sideways listing page has none of its own: outside its
    two blocks it must be empty, so it is compared with an empty page."""
    out = vp.load_readings(tree.thesis.joinpath(*READING_DIR), expected)
    out.update({p: vp.synthetic_reading([]) for p in sideways(listing) if p in expected})
    return out


def real_listing(tree, halves, readings, ledger):
    """The listing check against the scan, as FAIL lines."""
    vl = _load("validate_listing")
    if not vl.SCAN.exists():  # guard: listing-scan
        raise ScanMissing(vl.SCAN)
    drawn = {}
    try:
        return vl.check({h: {"lines": lines, "reading": readings[h],
                             "sheet": vl.half_page(h, drawn)} for h, lines in halves.items()},
                        ledger)
    except vl.ListingError as err:  # guard: listing-unreadable
        return [f"FAIL [listing] {err}"]


def listing_fails(tree, label, stem, halves, reads, listing):
    """FAIL lines for a chapter file's half pages. Adds the files the check reads to `reads`."""
    lpath = tree.thesis / "ledger" / f"{stem}.listing.json"
    paths = {h: tree.thesis.joinpath(*LISTING_READING_DIR, f"{h}.txt") for h in halves}
    reads |= {lpath, *paths.values()}  # claim: listing-files
    fails = []
    if not lpath.exists():  # guard: no-listing-ledger
        fails.append(f"FAIL {label} [ledger] the file has a listing but no listing ledger "
                     f"{tree.rel(lpath)}")
    readings = {h: p.read_text(encoding="utf-8").rstrip("\n").split("\n") if p.exists() else None
                for h, p in paths.items()}
    found = listing(tree, halves, readings, ve.load_json(lpath, {"settled": []}))
    return fails + [f.replace("FAIL ", f"FAIL {label} ", 1) for f in found]


# ----------------------------------------------------------------------------
# The tree
# ----------------------------------------------------------------------------
def page_of(text, offset):
    """The printed page whose marker comes last before offset, or '-'."""
    label = "-"
    for m in vp.MARKER.finditer(text, 0, offset):
        label = m.group(1)
    return label


def html_view(text):
    """The text with what may hold `<` without being HTML blanked out, offsets kept: each
    exact page marker, and, block by block (a blank line ends a block), every code span and
    every `$...$` formula."""
    def blank(m):
        return " " * len(m.group(1)) if m.group(1) else m.group(0)
    out = vp.MARKER.sub(lambda m: " " * len(m.group(0)), text)
    parts, last = [], 0
    for m in list(BLOCK_BREAK.finditer(out)) + [None]:  # guard: per-block
        stop = m.start() if m else len(out)
        block = out[last:stop]
        parts.append(MATHS.sub(blank, CODE_SPAN.sub(blank, block)))
        if m:
            parts.append(m.group(0))
            last = m.end()
    return "".join(parts)


def content_fails(tree, path, label, text):
    fails = []
    for m in FENCE.finditer(text):  # guard: code-block
        fails.append(f"FAIL {label} p. {page_of(text, m.start())} [content] a code block that "
                     "is not a page of printer output, in its place: no check reads it")
    for m in HTML_RAW.finditer(html_view(text)):  # guard: html
        fails.append(f"FAIL {label} p. {page_of(text, m.start())} [content] raw HTML "
                     f"{text[m.start():m.start() + 24]!r}: no check reads it")
    for m in IMAGE.finditer(text):
        target = (path.parent / m.group(1)).resolve()
        inside = any(target.is_relative_to(d.resolve()) for d in (tree.figures, tree.elements))
        if not (inside and target.is_file()):  # guard: image
            fails.append(f"FAIL {label} p. {page_of(text, m.start())} [content] image "
                         f"{m.group(1)!r} is not a file under figures/ or elements/")
    return fails


def tables_in(tree, label, stem, text, reads):
    """FAIL lines for every TABLE caption in a chapter file, and for unclaimed pipe tables.
    Adds each file the table check reads to the set `reads`."""
    fails, notes, claimed, seen = [], [], [], set()
    lpath = tree.thesis / "ledger" / f"{stem}.tables.json"
    jpath = tree.thesis / "readings" / "tables-judge.json"
    captions = list(vt.CAPTION.finditer(text))
    if captions and not lpath.exists():  # guard: no-table-ledger
        fails.append(f"FAIL {label} [ledger] the file has tables but no tables ledger "
                     f"{tree.rel(lpath)}")
    if captions:  # claim: table-files
        reads |= {lpath, jpath}
    ledger = vt.load_json(lpath, {"settled": []})
    judge = vt.load_json(jpath, {"readings": {}})
    for m in captions:
        number = vp.table_key(m)
        where = f"{label} p. {page_of(text, m.start())}"
        if number in seen:  # guard: table-twice
            fails.append(f"FAIL {where} TABLE {number} [table] captioned twice: only the first "
                         "is checked (a table continued on another page is captioned "
                         f"`TABLE {m.group(2)} (continued)` there)")
            continue
        seen.add(number)
        t = vt.find_table(text, number)
        if t:
            claimed.append((t["start"], t["end"]))
        crop = vp.table_crop(number)
        if not (tree.figures / f"{crop}.png").exists():  # guard: table-crop
            fails.append(f"FAIL {where} TABLE {number} [table] no crop figures/{crop}.png to "
                         "check it against")
        rpath = tree.thesis.joinpath(*TABLE_READING_DIR, f"{crop}.json")
        reads.add(rpath)
        reading = json.loads(rpath.read_text(encoding="utf-8")) if rpath.exists() else None
        f, n = table_fails(where, text, number, reading, ledger, judge)
        fails += f
        notes += n
    # A list of tables or figures is not a table: the prose check reads it, and list_fails()
    # checks its entries. Only a list table inside a list section is claimed this way.
    claimed += vp.list_sections(text)[1]
    for m in PIPE_LINE.finditer(text):
        if not any(a <= m.start() <= b for a, b in claimed):  # guard: table-orphan
            fails.append(f"FAIL {label} p. {page_of(text, m.start())} [table] a pipe table no "
                         "TABLE caption claims, so nothing checks it")
            claimed.append((m.start(), _block_end(text, m.start())))
    return fails, notes


# A figure's caption, as tools/validate_prose.py leaves it: a paragraph starting `FIG. 3.4`.
# Masters keep the printed line breaks, so a body line wrapped to start with `FIG. 3.4` is not
# a caption: only a line at the start of the file, after a blank line (spaces allowed, as in
# BLOCK_BREAK) or after a page marker. The page is read at the caption, group `cap`. The space
# after `FIG.` may be missing, as the typist left it out of `FIG.3.6` on p. 70.
FIG_CAPTION = re.compile(r"(?:\A|\n[ \t]*\n|-->[ \t]*\n)(?P<cap>\*?FIG\.\s*"
                         r"((?:[1-9][0-9]*|[A-Z])\.[1-9][0-9]*)\b)")
FRONT_MATTER = "Front matter"


def captions_in(label, text):
    """{(kind, number): [(file label, printed page)]} for every TABLE and FIG. caption."""
    out = {}
    for kind, pat, group in (("TABLE", vt.CAPTION, 2), ("FIG.", FIG_CAPTION, 2)):
        for m in pat.finditer(text):
            if kind == "TABLE" and vp.table_key(m) != m.group(2):
                continue  # guard: list-continued (a continued part is not a list entry)
            at = m.start("cap") if "cap" in pat.groupindex else m.start()
            out.setdefault((kind, m.group(group)), []).append((label, page_of(text, at)))
    return out


def crop_pages(regions, pmap):
    """{(kind, number): printed page} for each table-n-n and fig-n-n crop in CROPS."""
    printed = {p["index"]: p["printed"] for p in pmap["pages"]}
    out = {}
    for name, crop in regions["crops"].items():
        m = re.fullmatch(r"(table|fig)-([0-9]+|[a-z])-([0-9]+)", name)
        if m:
            kind = "TABLE" if m.group(1) == "table" else "FIG."
            out[(kind, f"{m.group(2).upper()}.{m.group(3)}")] = printed.get(crop[0])
    return out


def number_section(number):
    """The page map section a table or figure number belongs to: 3.1 in Chapter III, A.1 in
    Appendix A."""
    head = number.split(".")[0]
    if not head.isdigit():
        return f"Appendix {head}"
    n, out = int(head), ""
    for value, numeral in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= value:
            out, n = out + numeral, n - value
    return f"Chapter {out}"


def list_fails(label, section, entries, captions, page_sections, crops, written, complete):
    """(FAIL lines, notes) for one chapter file's list of tables and figures (SE-32).

    Each entry's page must be a printed page of the thesis, in the section its number names; it
    must be the page of the table's or figure's crop, and of its caption in any checked chapter
    file. An entry whose chapter is checked must find its caption there. One whose chapter is not
    written yet, with no crop either, is listed in a note, and fails under --complete."""
    fails, unverified = [], []
    if entries and section != FRONT_MATTER:  # guard: list-front-matter
        fails.append(f"FAIL {label} [list] a list of tables or figures outside the front matter")
    for e in entries:
        key, page = (e["kind"], e["number"]), e["page"]
        where = f"{label} p. {e['where']} line {e['line']} {e['kind']} {e['number']}"
        sec = page_sections.get(page)
        if sec is None:  # guard: list-page
            fails.append(f"FAIL {where} [list] page {page} is not a printed page of the thesis")
            continue
        if sec != number_section(e["number"]):  # guard: list-section
            fails.append(f"FAIL {where} [list] page {page} is in {sec}, but "
                         f"{e['kind']} {e['number']} belongs to {number_section(e['number'])}")
            continue
        if key in crops and crops[key] != page:  # guard: list-crop
            fails.append(f"FAIL {where} [list] listed on p. {page}, but its crop is on "
                         f"p. {crops[key]}")
        for file, cap_page in captions.get(key, []):
            if cap_page != page:  # guard: list-caption-page
                fails.append(f"FAIL {where} [list] listed on p. {page}, but its caption is on "
                             f"p. {cap_page} of {file}")
        if key not in captions and sec in written:  # guard: list-caption-missing
            fails.append(f"FAIL {where} [list] no {e['kind']} {e['number']} caption in the "
                         f"checked chapter file for {sec}")
        elif key not in captions and key not in crops:
            unverified.append(e["number"])
    notes = []
    if unverified and complete:  # guard: list-unverified
        fails.append(f"FAIL {label} [list] {len(unverified)} entries not cross-checked, their "
                     f"chapters not written yet: {', '.join(unverified)}")
    elif unverified:
        notes.append(f"{label}: {len(unverified)} list entries wait for their chapters to be "
                     f"written before their pages are cross-checked: {', '.join(unverified)}")
    return fails, notes


def _block_end(text, start):
    """End of the run of pipe-table lines starting at start (one FAIL per orphan table)."""
    end = start
    for m in PIPE_LINE.finditer(text, start):
        if text[end:m.start()].strip():
            break
        end = m.end()
    return end


def stray_files(tree, reads):
    """FAIL lines for any file under thesis/, figures/ or elements/ that no check reads.

    reads: every path the run read or would read for a checked chapter file (its page
    readings, ledgers, table readings named by its captions, and the shared readings files
    when some checked file needs them), plus every chapter file that exists. A file under
    thesis/ is accepted only if it is in that set, never by the shape of its name."""
    fails = []
    ok = {p.resolve() for p in reads}
    for p in sorted(tree.thesis.rglob("*")) if tree.thesis.exists() else []:
        if p.is_dir():
            continue
        if p.resolve() not in ok:  # guard: stray-thesis
            fails.append(f"FAIL {tree.rel(p)} [coverage] no check reads this file (a reading or "
                         "ledger must belong to a checked chapter file, a caption or a formula)")
    for p in sorted(tree.figures.glob("*")) if tree.figures.exists() else []:
        if p.suffix != ".png" or p.is_dir():  # guard: stray-figures
            fails.append(f"FAIL {tree.rel(p)} [coverage] figures/ holds only PNG crops")
    models = {p.stem for p in tree.elements.glob("*.json")} if tree.elements.exists() else set()
    for p in sorted(tree.elements.glob("*")) if tree.elements.exists() else []:
        if p.suffix == ".json":
            continue
        m = re.fullmatch(r"(.+?)(\.preview\.png|\.svg)", p.name)
        if not m or m.group(1) not in models:  # guard: stray-elements
            fails.append(f"FAIL {tree.rel(p)} [coverage] not a model, or generated from a model "
                         "that is not there")
    return fails


def check_tree(tree, legacy=LEGACY, complete=False, diagrams=real_diagrams, regions=None,
               listing=real_listing):
    """Every check. Returns {"fails": [line], "notes": [line], "info": [line]}.

    regions: where each crop sits on its page (validate_prose.crop_regions()); None reads
    tools/measure.py's CROPS when a chapter file has a table or an image link."""
    fails, notes, info = [], [], []
    chapters, sections, f = coverage(tree)
    fails += f
    names = {n for n, *_ in chapters}
    for name in legacy:
        if chapters and name not in names:  # guard: legacy-unknown
            fails.append(f"FAIL thesis/{name} [legacy] in LEGACY but not a chapter file in "
                         "ROADMAP.md")
    todo, reads, written = [], set(), {}
    for name, section, expected in chapters:
        path = tree.thesis / name
        label = f"thesis/{name}"
        printed = [p for p in expected if not vp.unnumbered(p)]
        span = f"{section}, pp. {printed[0]}-{printed[-1]}" if printed else section
        reads.add(path)
        if not path.exists():
            if complete:  # guard: pending
                fails.append(f"FAIL {label} [pending] not written yet ({span})")
            else:
                info.append(f"PENDING {label} ({span}): not written yet")
            continue
        if name in legacy:
            if sha(path) != legacy[name]:  # guard: legacy-changed
                fails.append(f"FAIL {label} [legacy] changed since it was exempted: convert it "
                             "(page markers, readings, ledgers) and remove its LEGACY entry")
            elif complete:  # guard: legacy-complete
                fails.append(f"FAIL {label} [legacy] not converted yet ({span})")
            else:
                info.append(f"LEGACY {label} ({span}): written before page markers, not checked;"
                            " pinned to its bytes")
            continue
        todo.append((name, path, label, expected))
        written[section] = name
    listed_pages, texts, halves = listing_pages(tree), {}, {}
    for name, path, label, expected in todo:
        texts[name], halves[name], f = split_listing(
            label, path.read_text(encoding="utf-8"),
            {p: names for p, names in listed_pages.items() if p in expected})
        fails += f
    ocr_dir = tree.thesis.joinpath(*READING_DIR)
    second_path = tree.thesis / "readings" / "equations.json"
    prose_judge = tree.thesis / "readings" / "judge.json"
    eq_judge = tree.thesis / "readings" / "equations-judge.json"
    second = ve.load_json(second_path, {"readings": {}})
    for name, path, label, expected in todo:
        text, stem = texts[name], Path(name).stem
        readings = page_readings(tree, expected, listed_pages)
        lpath = tree.thesis / "ledger" / f"{stem}.json"
        epath = tree.thesis / "ledger" / f"{stem}.equations.json"
        reads |= {ocr_dir / f"{vp.stem(p)}.json" for p in expected
                  if p not in sideways(listed_pages)}
        reads |= {lpath, epath, prose_judge}
        if not lpath.exists():  # guard: no-ledger
            fails.append(f"FAIL {label} [ledger] no prose ledger {tree.rel(lpath)} (run "
                         "tools/validate_prose.py settle, which writes it)")
        ledger, bad = vp.load_ledger(lpath)
        f, n = prose_fails(label, text, expected, readings, ledger,
                           vp.load_judge(prose_judge), bad, regions)
        fails += f
        notes += n
        pages, _ = vp.parse_pages(text)
        has_formula = any(ve.formulas(text[a:b]) for a, b in pages.values())
        if has_formula:  # claim: formula-files
            reads |= {second_path, eq_judge}
        if has_formula and not epath.exists():  # guard: no-eq-ledger
            fails.append(f"FAIL {label} [ledger] the file has formulas but no equations ledger "
                         f"{tree.rel(epath)}")
        if has_formula and not second_path.exists():  # guard: no-second
            fails.append(f"FAIL {label} [reading] the file has formulas but there is no second "
                         f"readings file {tree.rel(second_path)}")
        index = {}
        for other, otext in texts.items():  # guard: eq-index
            if other != name:
                for t, v in ve.tags_in_text(otext, other, sections).items():
                    index.setdefault(t, v)
        f, n = equation_fails(label, text, expected, readings, second,
                              ve.load_json(eq_judge, {"readings": {}}),
                              ve.load_json(epath, ve.EMPTY_LEDGER), sections, index)
        fails += f
        notes += n
        f, n = tables_in(tree, label, stem, text, reads)
        fails += f
        notes += n
        fails += content_fails(tree, path, label, text)
        if halves[name]:
            fails += listing_fails(tree, label, stem, halves[name], reads, listing)
        info.append(f"checked {label}: {len(pages)} pages")
    # The lists of tables and figures (SE-32), against every checked file's captions, the
    # crops and the page map.
    listed = {name: vp.list_sections(texts[name])[0] for name, *_ in todo}
    if any(listed.values()):
        pmap = json.loads(tree.page_map.read_text(encoding="utf-8"))
        crops = crop_pages(vp.crop_regions() if regions is None else regions, pmap)
        captions = {}
        for name, path, label, expected in todo:
            for key, found in captions_in(label, texts[name]).items():
                captions.setdefault(key, []).extend(found)
        section_of = {v: k for k, v in written.items()}
        for name, path, label, expected in todo:
            f, n = list_fails(label, section_of[name], listed[name], captions, sections, crops,
                              set(written), complete)
            fails += f
            notes += n
    fails += stray_files(tree, reads)
    lines, line = diagrams(tree)
    fails += lines
    info.append(line)
    info.insert(0, f"{len(chapters)} chapter files in ROADMAP.md: {len(todo)} checked, "
                   f"{sum(1 for i in info if i.startswith('LEGACY'))} legacy, "
                   f"{sum(1 for i in info if i.startswith('PENDING'))} not written yet")
    return {"fails": list(dict.fromkeys(fails)), "notes": notes, "info": info}


def report(result):
    for line in result["info"]:
        print(line)
    for n in result["notes"]:
        print(f"NOTE {n}")
    for line in result["fails"]:
        print(line)
    code = 1 if result["fails"] else 0  # guard: exit
    print("clean" if code == 0 else f"{len(result['fails'])} FAIL")
    return code


# ----------------------------------------------------------------------------
# fixtures: SE-5's Done when. A broken diagram, table, equation and prose page each make the
# check exit non-zero, and the verified ones exit 0. Every case goes through the same
# prose_fails / equation_fails / table_fails / diagram_fails the tree check uses.
# ----------------------------------------------------------------------------
def prose_fixture():
    text = vp.reference_master()
    readings = vp.load_readings(vp.FIXTURES / "rapidocr", vp.REFERENCE_PAGES)
    ledger, bad = vp.load_ledger(vp.FIXTURES / "ledger.json")
    judge = vp.load_judge(vp.FIXTURES / "judge.json")

    def run(t):
        return prose_fails("reference pages", t, vp.REFERENCE_PAGES, readings, ledger,
                           judge, bad)[0]
    plants = [(p["id"], p["note"], p["expect"] == "flag", planted)
              for p, planted, _ in vp.apply_plants(text)]
    return run, text, plants


def equation_fixture():
    text, ocr, sections = ve.fixture_master(), ve.fixture_ocr(), ve.sections_map()
    second = ve.load_json(ve.FIXTURES / "readings.json", {"readings": {}})
    judge = ve.load_json(ve.FIXTURES / "judge.json", {"readings": {}})
    ledger = ve.load_json(ve.FIXTURES / "ledger.json", ve.EMPTY_LEDGER)

    def run(t):
        # Two chapter files, as in the thesis: each one's index is the other's equations.
        files, out = ve.split_fixture(t), []
        for name, pages, sub in files:
            index, others = {}, set()
            for other, opages, osub in files:
                if other != name:
                    index.update(ve.tags_in_text(osub, other, sections))
                    others |= set(opages)
            out += equation_fails(name, sub, pages, ocr, second, judge, ledger, sections,
                                  index, others)[0]
        return out
    plants = [(p["id"], p["note"], True, planted) for p, planted in ve.apply_plants(text)]
    return run, text, plants


def table_fixture():
    text = TABLE_SAMPLE.read_text(encoding="utf-8")
    number, crop = vt.FIXTURE["table"], vt.FIXTURE["crop"]
    reading = json.loads((vt.FIXTURES / "rapidocr" / f"{crop}.json").read_text(encoding="utf-8"))
    ledger = vt.load_json(vt.FIXTURES / "ledger.json", {"settled": []})
    judge = vt.load_json(vt.FIXTURES / "judge.json", {"readings": {}})

    def run(t):
        return table_fails(TABLE_SAMPLE.relative_to(ROOT).as_posix(), t, number, reading,
                           ledger, judge)[0]
    plants = [(p["id"], p["note"], True, planted) for p, planted in vt.apply_plants(text, number)]
    return run, text, plants


def apply_diagram_plant(plant, models, figure_names, committed, regen):
    """(models, figure names, committed crops, regen) with one planted error, all copies."""
    models = json.loads(json.dumps(models))
    figure_names, committed = list(figure_names), dict(committed)
    generated, files = regen
    regen = (generated, {mid: dict(f) for mid, f in files.items()})
    op = plant["op"]
    if op == "replace":
        hits = [0]

        def sub(v):
            if isinstance(v, dict):
                return {k: sub(x) for k, x in v.items()}
            if isinstance(v, list):
                return [sub(x) for x in v]
            if v == plant["find"] and type(v) is type(plant["find"]):
                hits[0] += 1
                return plant["replace"]
            return v
        model = models[plant["model"]]
        models[plant["model"]] = {k: (sub(x) if k in plant["fields"] else x)
                                  for k, x in model.items()}
        if hits[0] != plant["count"]:
            sys.exit(f"error: plant {plant['id']}: {plant['find']!r} found {hits[0]} times in "
                     f"{plant['fields']} of {plant['model']}, not {plant['count']}")
    elif op == "drop":
        models[plant["model"]].pop(plant["field"])
    elif op == "append":
        models[plant["model"]][plant["field"]].append(plant["value"])
    elif op == "add-field":
        models[plant["model"]][plant["field"]] = plant["value"]
    elif op == "new-model":
        models[plant["value"]["id"]] = plant["value"]
    elif op == "crop-short":
        committed[plant["crop"]] = committed[plant["crop"]][:-plant["rows"]]
    elif op == "new-figure":
        figure_names.append(plant["name"])
    elif op == "edit-generated":  # a hand edit: text appended to a committed generated file
        regen[1][plant["model"]][plant["kind"]] += plant["text"].encode("utf-8")
    else:
        sys.exit(f"error: plant {plant['id']}: unknown op {op!r}")
    return models, figure_names, committed, regen


def diagram_fixture():
    tree = Tree(ROOT)
    measure, crops, measured = measure_scan(tree)
    models = {p.stem: json.loads(p.read_text(encoding="utf-8"))
              for p in sorted(tree.elements.glob("*.json"))}
    figure_names = [p.stem for p in sorted(tree.figures.glob("*.png"))]
    committed = committed_crops(tree, crops)
    base = (models, figure_names, committed, measure.load_regen(tree.elements))

    def run(state):
        return diagram_fails(measure, crops, measured, *state)
    plants = json.loads(DIAGRAM_PLANTS.read_text(encoding="utf-8"))["plants"]
    return run, base, [(p["id"], p["note"], p.get("expect", "flag") == "flag",
                        apply_diagram_plant(p, *base)) for p in plants]


def region_fixture():
    """pp. 68 and 97, a figure and a table, through the prose check (SE-30)."""
    text = vp.region_master()
    readings = vp.load_readings(vp.REGION_FIXTURES / "rapidocr", vp.REGION_PAGES)
    ledger, bad = vp.load_ledger(vp.REGION_FIXTURES / "ledger.json")
    judge = vp.load_judge(vp.REGION_FIXTURES / "judge.json")

    def run(t):
        return prose_fails("table and figure pages", t, vp.REGION_PAGES, readings, ledger,
                           judge, bad)[0]
    plants = [(p["id"], p["note"], True, planted)
              for p, planted, _ in vp.apply_plants(text, vp.REGION_FIXTURES / "plants.json")]
    return run, text, plants


def divider_fixture():
    """Two unnumbered divider pages, marked by PDF index, through the prose check (SE-31)."""
    text = vp.divider_master()
    readings = vp.load_readings(vp.DIVIDER_FIXTURES / "rapidocr", vp.DIVIDER_PAGES)
    ledger, bad = vp.load_ledger(vp.DIVIDER_FIXTURES / "ledger.json")
    judge = vp.load_judge(vp.DIVIDER_FIXTURES / "judge.json")

    def run(t):
        return prose_fails("divider pages", t, vp.DIVIDER_PAGES, readings, ledger,
                           judge, bad)[0]
    plants = [(p["id"], p["note"], True, planted)
              for p, planted, _ in vp.apply_plants(text, vp.DIVIDER_FIXTURES / "plants.json")]
    return run, text, plants


def list_fixture():
    """The real list of tables, pp. viii and ix (SE-32): its prose against the scan, and its
    entries against the page map, the crops in tools/measure.py and the two real captions of
    the table and figure pages (TABLE 4.4 on p. 97, FIG. 3.4 on p. 68)."""
    text = vp.list_master()
    readings = vp.load_readings(vp.LIST_FIXTURES / "rapidocr", vp.LIST_PAGES)
    ledger, bad = vp.load_ledger(vp.LIST_FIXTURES / "ledger.json")
    judge = vp.load_judge(vp.LIST_FIXTURES / "judge.json")
    tree = Tree(ROOT)
    _, by_page, _ = coverage(tree)
    crops = crop_pages(vp.crop_regions(), json.loads(tree.page_map.read_text(encoding="utf-8")))
    captions = captions_in("table and figure pages", vp.region_master())
    label = "list of tables"

    def run(t):
        entries = vp.list_sections(t)[0]
        return (prose_fails(label, t, vp.LIST_PAGES, readings, ledger, judge, bad)[0]
                + list_fails(label, FRONT_MATTER, entries, captions, by_page, crops, set(),
                             False)[0])
    plants = [(p["id"], p["note"], True, planted)
              for p, planted, _ in vp.apply_plants(text, vp.LIST_FIXTURES / "plants.json")]
    return run, text, plants


FIXTURES = {"prose": prose_fixture, "prose-regions": region_fixture,
            "prose-dividers": divider_fixture, "prose-lists": list_fixture,
            "equations": equation_fixture,
            "tables": table_fixture, "diagrams": diagram_fixture}


def cmd_fixtures(only=None):
    kind, _, plant_id = (only or "").partition(":")
    if only and kind not in FIXTURES:
        sys.exit(f"error: --only takes one of {', '.join(FIXTURES)}, optionally :PLANT")
    status = 0
    print("| Content | Case | What | FAIL lines | Exit | Expected |")
    print("|---|---|---|---|---|---|")
    for name, build in FIXTURES.items():
        if only and name != kind:
            continue
        run, base, plants = build()
        clean = run(base)
        if only and not plant_id:
            for line in clean:
                print(line)
            return 1 if clean else 0
        if not only:
            ok = not clean
            status |= not ok
            print(f"| {name} | verified | the committed fixture | {len(clean)} | "
                  f"{1 if clean else 0} | 0{'' if ok else ' (WRONG)'} |")
        for pid, note, must_flag, state in plants:
            if only and pid != plant_id:
                continue
            new = [line for line in run(state) if line not in clean]
            if only:
                for line in new:
                    print(line)
                return 1 if new else 0
            if must_flag and not new:
                status = 1
            want = "1" if must_flag else "0 or 1 (a known limit)"
            print(f"| {name} | {pid} | {note} | {len(new)} | {1 if new else 0} | {want}"
                  f"{' (WRONG)' if must_flag and not new else ''} |")
    if only:
        sys.exit(f"error: no plant {plant_id!r} in the {kind} fixture")
    print("\nfixtures " + ("passed" if status == 0 else "FAILED"))
    return status


# ----------------------------------------------------------------------------
# Self-test: every guard on a synthetic tree in a temporary folder; no scan needed
# ----------------------------------------------------------------------------
SYN_ROADMAP = """# ROADMAP

| File | Content | Printed pp. |
|---|---|---|
| `00-front.md` | Front | i–ii |
| `01-one.md` · `02-two.md` | Ch I, II | 1–4 |
| `03…04-app-a–b.md` | Appendices | 5–end |
"""
SYN_SECTIONS = [("Front matter", ["i", "ii"]), ("Chapter I", [None, "1", "2"]),  # None: a divider
                ("Chapter II", ["3", "4"]), ("Appendix A", ["5"]), ("Appendix B", ["6"])]
SYN_LINES = {"idx 2": ["CHAPTER I", "INTRODUCTION"],
             "1": ["The purpose of this study is a", "versatile procedure for walls."],
             "2": ["Thus a more economical analysis", "can be performed here."]}
SYN_TABLE = ("*TABLE 1.1  SMALL TABLE*\n\n"
             "| Type | Mode | Mass ε_F | Mass ε_S |\n|---|---|---|---|\n"
             "| (1,2) | 1 | 0.10 | -2.8 |\n| (1,2) | 2 | 35.0 | 0.018 |\n"
             "| (3/4) | 1 | 7.5 | 0.239 |\n")


# Where the synthetic crops sit: both on p. 2 (PDF index 4, after the cover-less front matter's
# two pages and Chapter I's divider), below the synthetic page readings' lines. SYN_REGIONS is the
# tree whose p. 2 holds TABLE 1.1; the base tree's scan has only the figure there.
SYN_REGIONS = {"crops": {"table-1-1": (4, 0, 1000, 2550, 2000),
                         "fig-1-1": (4, 0, 2100, 2550, 3000)}, "models": {}}
SYN_BASE_REGIONS = {"crops": {"fig-1-1": SYN_REGIONS["crops"]["fig-1-1"]}, "models": {}}


def syn_table_reading():
    """tools/validate_tables.py's synthetic reading of SYN_TABLE."""
    def seg(text, x0, y0, x1, y1):
        return {"text": text, "score": 1.0, "box": [x0, y0, x1, y1]}
    segs = [seg("TABLE 1.1 SMALL TABLE", 100, 50, 700, 100),
            seg("Type", 100, 300, 220, 350), seg("Mode", 400, 300, 520, 350),
            seg("Mass", 650, 250, 1050, 300), seg("εF", 650, 320, 750, 370),
            seg("εS", 950, 320, 1050, 370)]
    for mode, a, b, y in (("1", "0.10", "-2.8", 500), ("2", "35.0", "0.018", 600),
                          ("1", "7.5", "0.239", 700)):
        segs += [seg(mode, 440, y, 480, y + 50), seg(a, 650, y, 760, y + 50),
                 seg(b, 940, y, 1060, y + 50)]
    segs += [seg("(1,2)", 100, 800, 250, 850), seg("(3/4)", 100, 900, 250, 950)]
    return {"crop": "table-1-1", "size": [1200, 1000], "segments": segs, "dropped": []}


# Each synthetic page label (`idx N` for the divider) by its PDF index, as build_tree() numbers them.
SYN_INDEX = {p or f"idx {k}": k for k, p in enumerate(p for _, ps in SYN_SECTIONS for p in ps)}


def syn_chapter(lines=SYN_LINES):
    return "".join(f"<!-- page {p} -->\n\n" + " ".join(ls) + "\n\n" for p, ls in lines.items())


def build_tree(root):
    """A synthetic tree: five chapter files in ROADMAP.md, one written and clean, one legacy."""
    root = Path(root)
    pages, idx = [], 0
    secs = []
    for name, printed in SYN_SECTIONS:
        first = idx
        for p in printed:
            pages.append({"index": idx, "printed": p, "kind": "numbered" if p else "divider",
                          "section": name})
            idx += 1
        secs.append({"section": name, "first_index": first, "last_index": idx - 1,
                     "first_printed": [x for x in printed if x][0], "last_printed": printed[-1]})
    write(root / "source" / "page-map.json", json.dumps({"pages": pages, "sections": secs}))
    write(root / "ROADMAP.md", SYN_ROADMAP)
    write(root / "thesis" / "00-front.md", "# Front matter, before page markers\n")
    write(root / "thesis" / "01-one.md", syn_chapter())
    for p, ls in SYN_LINES.items():
        write(root / "thesis" / "readings" / "rapidocr" / f"{vp.stem(p)}.json",
              json.dumps(vp.synthetic_reading(ls, SYN_INDEX[p])))
    write(root / "thesis" / "ledger" / "01-one.json", json.dumps({"settled": [], "kept": []}))
    write(root / "thesis" / "readings" / "judge.json", '{"readings": {}}')
    (root / "figures").mkdir(parents=True, exist_ok=True)
    (root / "elements").mkdir(parents=True, exist_ok=True)
    return Tree(root)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def no_diagrams(tree):
    return [], "diagrams: synthetic, none"


def listing_cases(must, d):
    """The program listing: which blocks count as its half pages, which files the check reads,
    and what reaches the listing check. The check itself is stubbed: it needs the scan."""
    tree = build_tree(Path(d) / "listing")
    pmap = json.loads(tree.page_map.read_text(encoding="utf-8"))
    for p in pmap["pages"]:
        if p["printed"] in ("3", "4"):
            p["kind"] = "rotated_listing"
    write(tree.page_map, json.dumps(pmap))
    blocks = {h: f"```fortran {h}\nPANE   {n}     | X(1) = $A <b> {h}\n\nPANE   {n + 1} X\n```\n"
              for n, h in ((1, "3L"), (3, "3R"), (5, "4L"), (7, "4R"))}
    whole = ("<!-- page 3 -->\n\n" + blocks["3L"] + "\n" + blocks["3R"]
             + "\n<!-- page 4 -->\n\n" + blocks["4L"] + "\n" + blocks["4R"])
    write(tree.thesis / "ledger" / "02-two.json", json.dumps({"settled": [], "kept": []}))
    ledger = tree.thesis / "ledger" / "02-two.listing.json"
    folder = tree.thesis / "readings" / "listing"
    write(ledger, '{"settled": ["entry"]}')
    for h in blocks:
        write(folder / f"{h}.txt", f"one {h}\n\ntwo X\n\n")
    legacy = {"00-front.md": sha(tree.thesis / "00-front.md")}
    seen = []

    def stub(t, halves, readings, led):
        seen.append((t, halves, readings, led))
        return ["FAIL 3L PANE 1 column 5 [ink] text 'X', scan 'blank'"] if led["settled"] == [] else []

    def fails(text):
        seen.clear()
        write(tree.thesis / "02-two.md", text)
        return check_tree(tree, legacy, False, no_diagrams, SYN_BASE_REGIONS, stub)["fails"]
    got = fails(whole)
    must(not got, f"case 'listing-clean': {got}")
    want = {h: [f"PANE   {n}     | X(1) = $A <b> {h}", "", f"PANE   {n + 1} X"]
            for n, h in ((1, "3L"), (3, "3R"), (5, "4L"), (7, "4R"))}
    must(len(seen) == 1 and seen[0][0] is tree and list(seen[0][1].items()) == list(want.items()),
         f"case 'listing-halves': the check was handed {seen}")
    must(seen[0][2] == {h: [f"one {h}", "", "two X"] for h in blocks}
         and seen[0][3] == {"settled": ["entry"]}, f"case 'listing-files': {seen}")
    for what, text, needle in (
            ("missing half", whole.replace(blocks["3R"], ""),
             "FAIL thesis/02-two.md p. 3 [listing] no block ```fortran 3R"),
            ("halves swapped", whole.replace(blocks["3L"] + "\n" + blocks["3R"],
                                             blocks["3R"] + "\n" + blocks["3L"]),
             "not in print order"),
            ("half on the wrong page", whole.replace(blocks["4L"], "").replace(
                blocks["3L"], blocks["3L"] + "\n" + blocks["4L"]), "p. 3 [content] a code block"),
            ("half given twice", whole.replace(blocks["3L"], blocks["3L"] + "\n" + blocks["3L"]),
             "p. 3 [content] a code block"),
            ("page not of the listing", whole.replace("fortran 4R", "fortran 5R"),
             "p. 4 [content] a code block"),
            ("block with no half named", whole.replace("```fortran 4R", "```fortran"),
             "p. 4 [content] a code block"),
            ("text beside the blocks", whole + "\nA stray line of words\n", "p. 4 line 29 "),
            ("page missing", whole.split("<!-- page 4")[0], "[page]")):
        got = fails(text)
        must([f for f in got if needle in f], f"case 'listing {what}' was accepted: {got}")
    # An upright page of printer output holds one block, beside text the prose check still reads.
    sideways_map = tree.page_map.read_text(encoding="utf-8")
    for p in pmap["pages"]:
        if p["printed"] == "4":
            p.update(kind="numbered", printout=True)
    write(tree.page_map, json.dumps(pmap))
    words = "Thus a more economical analysis"
    page_4 = tree.thesis.joinpath(*READING_DIR, f"{vp.stem('4')}.json")
    write(page_4, json.dumps(vp.synthetic_reading([words], 7)))
    code = "\n  4 | $A <b>\n"
    upright = whole.split("<!-- page 4")[0] + f"<!-- page 4 -->\n\n{words}\n\n```text 4{code}```\n"
    write(folder / "4.txt", "4 | $A <b>\n")
    for h in ("4L", "4R"):
        (folder / f"{h}.txt").unlink()
    got = fails(upright)
    must(not got, f"case 'upright-clean': {got}")
    must(list(seen[0][1]) == ["3L", "3R", "4"] and seen[0][1]["4"] == ["  4 | $A <b>"]
         and seen[0][2]["4"] == ["4 | $A <b>"], f"case 'upright-block': {seen}")
    for what, text, needle in (
            ("no block", upright.split("```text")[0], "p. 4 [listing] no block ```text 4 on"),
            ("called FORTRAN", upright.replace("```text 4", "```fortran 4"), "p. 4 [content] a code"),
            ("half called text", upright.replace("```fortran 3L", "```text 3L"),
             "p. 3 [content] a code"),
            ("a half page", upright.replace("```text 4", "```fortran 4L"), "p. 4 [content] a code"),
            ("other words", upright.replace("economical", "economic"), "p. 4 line 17 [prose missing]")):
        got = fails(text)
        must([f for f in got if needle in f], f"case 'upright {what}' was accepted: {got}")
    page_4.unlink()
    (folder / "4.txt").unlink()
    write(tree.page_map, sideways_map)
    for h in ("4L", "4R"):
        write(folder / f"{h}.txt", f"one {h}\n\ntwo X\n\n")
    # Its files belong to it: without the reading the check is told so, without the ledger the
    # run fails, and its FAIL lines name the chapter file.
    (folder / "3R.txt").unlink()
    fails(whole)
    must(seen[0][2]["3R"] is None and seen[0][2]["3L"], f"case 'listing-no-reading': {seen}")
    ledger.unlink()
    got = fails(whole)
    must([f for f in got if "no listing ledger thesis/ledger/02-two.listing.json" in f],
         f"case 'listing-no-ledger' was accepted: {got}")
    must("FAIL thesis/02-two.md 3L PANE 1 column 5 [ink] text 'X', scan 'blank'" in got,
         f"case 'listing-label': {got}")
    # A chapter file with no listing page never reaches the check, so its files are stray.
    (tree.thesis / "02-two.md").unlink()
    seen.clear()
    got = check_tree(tree, legacy, False, no_diagrams, SYN_BASE_REGIONS, stub)["fails"]
    must(not seen and [f for f in got if "listing/3L.txt [coverage]" in f],
         f"case 'listing-stray': {got}")

    kept_pages = []

    # real_listing, with the tool stubbed: what it is handed, no scan, and a page it cannot read.
    class Fake:
        SCAN = Path(d) / "listing" / "scan.pdf"

        class ListingError(Exception):
            pass

        @staticmethod
        def half_page(h, drawn):
            drawn[h] = 1
            kept_pages.append(len(drawn))
            if h == "9L":
                raise Fake.ListingError("9L is not half of a listing page")
            return "sheet " + h

        @staticmethod
        def check(halves, led):
            return [halves, led]
    kept = globals()["_load"]
    globals()["_load"] = lambda name: {"validate_listing": Fake}[name]
    try:
        try:
            real_listing(tree, {"3L": ["a"]}, {"3L": ["b"]}, "led")
            must(False, "case 'listing-scan': a missing scan was accepted")
        except ScanMissing:
            pass
        write(Fake.SCAN, "scan")
        got = real_listing(tree, {"3L": ["a"]}, {"3L": ["b"]}, "led")
        must(got == [{"3L": {"lines": ["a"], "reading": ["b"], "sheet": "sheet 3L"}}, "led"],
             f"case 'listing-real': {got}")
        real_listing(tree, {"3L": ["a"], "3R": ["a"]}, {"3L": ["b"], "3R": ["b"]}, "led")
        must(kept_pages == [1, 1, 2], f"case 'listing-drawn': {kept_pages}")
        got = real_listing(tree, {"9L": ["a"]}, {"9L": None}, {})
        must(got == ["FAIL [listing] 9L is not half of a listing page"],
             f"case 'listing-unreadable': {got}")
    finally:
        globals()["_load"] = kept


def list_cases(must):
    """list_fails(): each entry against the page map, the crops and the captions (SE-32)."""
    pages = {"60": "Chapter III", "96": "Chapter IV", "97": "Chapter IV", "242": "Appendix A"}
    crops = {("TABLE", "4.4"): "97"}
    caps = {("TABLE", "3.1"): [("thesis/03-x.md", "60")]}

    def run(number, page, kind="TABLE", written=("Chapter III",), complete=False,
            section=FRONT_MATTER, captions=caps):
        entry = {"kind": kind, "number": number, "page": page, "where": "viii", "line": 7}
        return list_fails("f", section, [entry], captions, pages, crops, set(written), complete)
    for number, page in (("3.1", "60"), ("4.4", "97")):
        f, n = run(number, page)
        must(not f and not n, f"case 'list-clean' {number} p. {page}: {f} {n}")
    f, n = run("A.1", "242")
    must(not f and n, f"case 'list-note': an unwritten chapter's entry gave {f} {n}")
    must(number_section("5.7") == "Chapter V" and number_section("A.1") == "Appendix A",
         "case 'list-number-section'")
    for case, needle, res in (
            ("list-page", "is not a printed page", run("3.1", "999")),
            ("list-section", "is in Chapter IV, but TABLE 3.1 belongs to Chapter III",
             run("3.1", "97")),
            ("list-crop", "but its crop is on p. 97", run("4.4", "96", written=())),
            ("list-caption-page", "but its caption is on p. 61",
             run("3.1", "60", captions={("TABLE", "3.1"): [("thesis/03-x.md", "61")]})),
            ("list-caption-missing", "no TABLE 3.1 caption", run("3.1", "60", captions={})),
            ("list-unverified", "entries not cross-checked", run("A.1", "242", complete=True)),
            ("list-front-matter", "outside the front matter", run("3.1", "60",
                                                                  section="Chapter I"))):
        must([x for x in res[0] if needle in x], f"case '{case}' was accepted: {res}")
    # An appendix table: its caption is found, and its crop is named in lower case.
    got = captions_in("c", "<!-- page 242 -->\n\nTABLE A.1  OPERATION COUNT\n\n"
                           "| a |\n|---|\n| 1 |\n")
    must(got == {("TABLE", "A.1"): [("c", "242")]}, f"case 'table-caption-appendix': {got}")
    must(vp.table_crop("A.1") == "table-a-1" and vp.table_crop("4.4") == "table-4-4",
         "case 'table-crop-appendix'")
    # A table continued on another page: its continued caption is not a second list entry.
    got = captions_in("c", "<!-- page 99 -->\n\nTABLE 4.6  FREQUENCIES\n\n| a |\n|---|\n| 1 |\n"
                           "\n<!-- page 100 -->\n\nTABLE 4.6 (continued)\n\n| a |\n|---|\n| 2 |\n")
    must(got == {("TABLE", "4.6"): [("c", "99")]}, f"case 'list-continued': {got}")
    # A body line wrapped to start with `FIG. 3.4` is not a second caption.
    text = ("<!-- page 68 -->\n\nFIG. 3.4  COUPLING IN LEVEL THREE\n\n<!-- page 70 -->\n"
            "FIG. 3.5  NEXT\n\nThe coupling is shown in\nFIG. 3.4 for the level three case.\n")
    got = captions_in("c", text)
    must(got == {("FIG.", "3.4"): [("c", "68")], ("FIG.", "3.5"): [("c", "70")]},
         f"case 'fig-caption-wrapped': {got}")
    # A caption after a line of spaces, or after a marker with a trailing space, still counts,
    # and on its own page; two captions in a row both count, the second with no space after
    # `FIG.` as printed on p. 70.
    text = ("<!-- page 68 -->\n\nSome text.\n   \nFIG. 3.4  ONE\n\n<!-- page 70 --> \n"
            "FIG. 3.5  TWO\n\nFIG.3.6  THREE\n")
    got = captions_in("c", text)
    must(got == {("FIG.", "3.4"): [("c", "68")], ("FIG.", "3.5"): [("c", "70")],
                 ("FIG.", "3.6"): [("c", "70")]}, f"case 'fig-caption-space': {got}")
    # A figure is matched to a FIG. caption, never to a TABLE caption with its number.
    f, _ = run("3.1", "60", kind="FIG.")
    must([x for x in f if "no FIG. 3.1 caption" in x], f"case 'list-kind' was accepted: {f}")


def self_check():
    """Each fail-closed case must produce its FAIL. Deleting a `# guard:` line, or making its
    condition never true, makes a case here fail."""
    def must(cond, what):
        if not cond:
            sys.exit(f"self-check: {what}")

    # diagram_line: every measure.py failure becomes a FAIL line with its path; none dropped.
    ids = {"m1"}
    got = [diagram_line(s, ids) for s in (
        "m1: horizontal line at y=3.05: model 3.050, scan 2.000",
        "crop-mismatch: figures/t.png is not the scan region it claims to be",
        "uncropped-figure: figures/u.png has no entry in CROPS, so nothing checks it",
        "unmeasured-verified: m2 is marked verified, but tools/measure.py has no measurement",
        "missing-model: m3.json is not in the elements folder",
        "something-new: a failure this script has never seen")]
    want = ["FAIL elements/m1.json [diagram horizontal line at y=3.05]",
            "FAIL figures/t.png [crop crop-mismatch]", "FAIL figures/u.png [crop uncropped-figure]",
            "FAIL elements/m2.json [diagram unmeasured-verified]",
            "FAIL elements/m3.json [diagram missing-model]", "FAIL elements/ [diagram] something-new"]
    for g, w in zip(got, want):
        must(g.startswith(w), f"case 'diagram-line': {g!r} does not start {w!r}")

    # real_diagrams: the tree check hands measure.evaluate the generated-file comparison
    # (SE-50). Without the scan, a stub measure module records what it was handed.
    sentinel, seen = object(), []

    class FakeMeasure:
        @staticmethod
        def load_regen(elements):
            return sentinel

        @staticmethod
        def evaluate(models, measured, figure_names, crop_ok, regen=None):
            seen.append(regen)
            return {"failures": []}
    real = {name: globals()[name] for name in ("measure_scan", "committed_crops")}
    globals()["measure_scan"] = lambda tree: (FakeMeasure, {}, {})
    globals()["committed_crops"] = lambda tree, names: {}  # the real one needs numpy
    try:
        with tempfile.TemporaryDirectory() as d:
            stub = Tree(d)
            stub.elements.mkdir()
            stub.figures.mkdir()
            real_diagrams(stub)
    finally:
        globals().update(real)
    must(seen == [sentinel], f"case 'real-diagrams-regen': evaluate was handed {seen!r}, not "
         "measure.load_regen's result")

    list_cases(must)
    with tempfile.TemporaryDirectory() as d:
        listing_cases(must, d)
        base = Path(d) / "base"
        tree = build_tree(base)
        legacy = {"00-front.md": sha(tree.thesis / "00-front.md")}
        clean = check_tree(tree, legacy, diagrams=no_diagrams, regions=SYN_BASE_REGIONS)
        must(not clean["fails"], f"the clean synthetic tree failed: {clean['fails']}")
        must(any(i.startswith("checked thesis/01-one.md") for i in clean["info"]),
             "the written chapter was not checked")
        must(sum(i.startswith("PENDING") for i in clean["info"]) == 3
             and sum(i.startswith("LEGACY") for i in clean["info"]) == 1,
             f"pending and legacy files were not listed: {clean['info']}")
        # The table path can pass: a captioned table with its crop, reading and ledger.
        tab = syn_chapter({**SYN_LINES, "2": SYN_LINES["2"]}).replace(
            "can be performed here.\n", "can be performed here.\n\n" + SYN_TABLE)
        n = 0

        def case(edit, needle, complete=False, leg=None, diagrams=no_diagrams, absent=None,
                 regions=SYN_BASE_REGIONS):
            """Copy the base tree, apply edit(tree), and require a FAIL containing needle."""
            nonlocal n
            n += 1
            t = Tree(Path(d) / f"case{n}")
            import shutil
            shutil.copytree(base, t.root)
            edit(t)
            try:
                res = check_tree(t, legacy if leg is None else leg, complete, diagrams,
                                 regions)
            except Exception as err:  # a missing guard can also show up as a crash
                sys.exit(f"self-check: case {needle!r} crashed instead of failing cleanly: {err!r}")
            if absent is not None:
                must(not [f for f in res["fails"] if absent in f],
                     f"case {absent!r}: unexpected FAIL {res['fails']}")
                return res
            must([f for f in res["fails"] if needle in f],
                 f"case {needle!r} was accepted (failures: {res['fails']})")
            return res

        def edit_file(rel, old, new):
            def go(t):
                p = t.root / rel
                text = p.read_text(encoding="utf-8")
                must(old in text, f"bad case text {old!r} in {rel}")
                write(p, text.replace(old, new, 1))
            return go

        def put(rel, text="x"):
            return lambda t: write(t.root / rel, text)

        def rm(rel):
            return lambda t: (t.root / rel).unlink()
        ch = "thesis/01-one.md"

        def swap(t):
            """Pages 1 and 2 of the written chapter change places."""
            text = (t.root / ch).read_text(encoding="utf-8")
            one, two = text.index("<!-- page 1 -->"), text.index("<!-- page 2 -->")
            write(t.root / ch, text[:one] + text[two:].rstrip() + "\n\n" + text[one:two])
        fails = case(swap, "p. 1 line")["fails"]  # one finding for the pair (SE-36)
        must(len(fails) == 1 and "marker out of order, after p. 2" in fails[0],
             f"two swapped pages gave {fails}")
        # Coverage: ROADMAP.md against the page map.
        case(edit_file("ROADMAP.md", "| 1–4 |", "| 1–5 |"), "[coverage] 01-one.md + 02-two.md")
        case(edit_file("ROADMAP.md", "| 5–end |", "| 4–end |"), "[coverage] 03-app-a.md")
        case(edit_file("ROADMAP.md", "| i–ii |", "| i |"), "is not a page range")
        case(edit_file("ROADMAP.md", "| `03…04-app-a–b.md` | Appendices | 5–end |\n", ""),
             "3 chapter files, but")
        case(edit_file("ROADMAP.md", "`03…04-app-a–b.md`", "`03…04-app-a–c.md`"),
             "2 numbers but 3 letters")
        case(edit_file("ROADMAP.md", "`02-two.md`", "`2-two.md`"), "is not a chapter file name")
        case(edit_file("ROADMAP.md", "`01-one.md` · `02-two.md`", "`02-one.md` · `01-two.md`"),
             "should start 01-")
        case(lambda t: write(t.roadmap, "# ROADMAP\n"), "no chapter table found")
        # Legacy and pending.
        case(edit_file("thesis/00-front.md", "before", "after"), "[legacy] changed since")
        case(lambda t: None, "[legacy] in LEGACY but not", leg={**legacy, "09-gone.md": "0"})
        case(lambda t: None, "[legacy] not converted yet", complete=True)
        case(lambda t: None, "[pending] not written yet", complete=True)
        # A chapter file: page structure, readings, ledgers (through the prose check).
        case(lambda t: write(t.root / ch, " ".join(SYN_LINES["1"]) + "\n"), "no page markers")
        case(lambda t: write(t.root / ch, syn_chapter({"1": SYN_LINES["1"]})),
             "p. 2 line 1 [page]")
        case(rm("thesis/readings/rapidocr/p002.json"), "[reading] no second reading")
        # Unnumbered pages (SE-31): the divider before p. 1 is marked `idx 2` and checked as
        # prose; unmarked, misplaced, changed or of an unknown kind, it fails.
        case(lambda t: write(t.root / ch, syn_chapter({k: v for k, v in SYN_LINES.items()
                                                       if k != "idx 2"})), "p. idx 2 line 1 [page]")
        case(lambda t: write(t.root / ch, syn_chapter({"1": SYN_LINES["1"],
                                                       "idx 2": SYN_LINES["idx 2"],
                                                       "2": SYN_LINES["2"]})),
             "out of the page map's order")
        case(edit_file(ch, "INTRODUCTION", "INTRODUCTON"), "p. idx 2 line 3 [prose")
        case(rm("thesis/readings/rapidocr/idx002.json"), "p. idx 2 line 1 [reading]")
        case(edit_file("source/page-map.json", '"kind": "divider"', '"kind": "blank"'),
             "PDF page 2 is of kind 'blank'")
        case(rm("thesis/ledger/01-one.json"), "[ledger] no prose ledger")
        case(put("thesis/ledger/01-one.json", "{"), "[ledger]")
        # Equations: run on every checked file, with its own ledger and second readings.
        case(edit_file(ch, "here.", "here, by Eq. (1.9)."), "[reference (1.9)]")
        case(edit_file(ch, "here.", "here $x_{1}$."), "[ledger] the file has formulas")
        case(edit_file(ch, "here.", "here $x_{1}$."), "no second readings file")
        def formula_tree(t):
            edit_file(ch, "here.", "here $x_{1}$.")(t)
            put("thesis/ledger/01-one.equations.json", json.dumps(ve.EMPTY_LEDGER))(t)
            put("thesis/readings/equations.json", '{"readings": {}}')(t)
            put("thesis/readings/equations-judge.json", '{"readings": {}}')(t)
        case(formula_tree, "[locate $x_{1}$]")
        case(formula_tree, None, absent="[coverage]")  # a formula claims the readings files
        # The thesis-wide equation index: a restatement of Eq. (1.1) in the Chapter II file
        # passes when the Chapter I file defines it, and fails when nothing does.
        eq1 = "\n\n$$[A] = [B] \\tag{1.1}$$\n"
        two = "<!-- page 3 -->\n\nRestated:" + eq1 + "\n<!-- page 4 -->\n\nEnd.\n"

        def restate(define):
            def go(t):
                if define:
                    edit_file(ch, "here.", "here." + eq1)(t)
                write(t.thesis / "02-two.md", two)
            return go
        case(restate(False), "[tag (1.1)] (1.1) is not in this chapter's numbering")
        case(restate(True), None, absent="[tag (1.1)]")
        # Tables.
        case(edit_file(ch, "can be performed here.\n", "can be performed here.\n\n" + SYN_TABLE),
             "no tables ledger")
        case(edit_file(ch, "can be performed here.\n", "can be performed here.\n\n" + SYN_TABLE),
             "no crop figures/table-1-1.png")
        case(edit_file(ch, "can be performed here.\n", "can be performed here.\n\n" + SYN_TABLE),
             "TABLE 1.1 [reading] no RapidOCR reading")
        case(edit_file(ch, "can be performed here.\n",
                       "can be performed here.\n\n" + SYN_TABLE + "\n" + SYN_TABLE),
             "captioned twice")
        # A part continued on another page is a table of its own, with its own crop; a second
        # caption of the same continued part is still captioned twice.
        cont = SYN_TABLE.replace("*TABLE 1.1  SMALL TABLE*", "TABLE 1.1 (continued)")
        case(edit_file(ch, "can be performed here.\n",
                       "can be performed here.\n\n" + SYN_TABLE + "\n" + cont),
             "no crop figures/table-1-1-continued.png")
        case(edit_file(ch, "can be performed here.\n",
                       "can be performed here.\n\n" + SYN_TABLE + "\n" + cont),
             None, absent="captioned twice")
        case(edit_file(ch, "can be performed here.\n",
                       "can be performed here.\n\n" + cont + "\n" + cont),
             "TABLE 1.1 (continued) [table] captioned twice")
        case(edit_file(ch, "can be performed here.\n",
                       "can be performed here.\n\n| a | b |\n|---|---|\n| 1 | 2 |\n"),
             "a pipe table no TABLE caption claims")

        def table_tree(t, cell="0.239"):
            write(t.root / ch, tab.replace("0.239", cell))
            write(t.figures / "table-1-1.png", "png")
            write(t.thesis / "ledger" / "01-one.tables.json", '{"settled": []}')
            write(t.thesis / "readings" / "tables" / "table-1-1.json",
                  json.dumps(syn_table_reading()))
            write(t.thesis / "readings" / "tables-judge.json", '{"readings": {}}')
        case(table_tree, None, absent="TABLE 1.1 [", regions=SYN_REGIONS)
        case(table_tree, None, absent="[coverage]", regions=SYN_REGIONS)  # it claims its files
        # The prose check leaves the table and a figure out, by their crops' regions (SE-30).
        case(table_tree, None, absent="[prose", regions=SYN_REGIONS)
        case(table_tree, None, absent="[region]", regions=SYN_REGIONS)
        # A table crop on the page that no TABLE caption claims fails, so a table cannot vanish
        # from the master unseen (the base tree's chapter has none of TABLE 1.1).
        case(lambda t: None, "[region] the scan page holds the crop table-1-1",
             regions=SYN_REGIONS)

        def figure_tree(name):
            def go(t):
                table_tree(t)
                write(t.figures / f"{name}.png", "png")
                edit_file(ch, "can be performed here.\n",
                          f"can be performed here.\n\n![F](../figures/{name}.png)\n")(t)
            return go
        case(figure_tree("fig-1-1"), None, absent="[prose", regions=SYN_REGIONS)
        case(figure_tree("fig-1-1"), None, absent="[region]", regions=SYN_REGIONS)
        case(figure_tree("fig-9-9"), "[region] image '../figures/fig-9-9.png' has no crop",
             regions=SYN_REGIONS)
        # A table reading no caption names is stray, even beside a captioned table.
        case(lambda t: (table_tree(t), put("thesis/readings/tables/table-9-9.json", "{}")(t)),
             "table-9-9.json [coverage]")
        case(lambda t: table_tree(t, "0.229"), "TABLE 1.1 [cell row 3, column 4]")
        # judge-first: an entry an agent settled needs the blind judge's reading of its crop, in
        # the tree's own judge file for that check (SE-65).
        unread = "settled by an agent, but the judge has not read its crop"

        def settle_by_agent(kind, judged):
            """A tree with one disagreement an agent settled, its crop read by the judge or
            not; judged None: the tree has no judge file at all."""
            base_entry = {"scan": "master", "by": "agent", "evidence": "t", "reason": "t"}

            def go(t):
                readings = t.thesis / "readings"
                ledger = t.thesis / "ledger"
                if kind == "prose":
                    edit_file(ch, "versatile", "versatlle")(t)
                    ocr = vp.load_readings(readings / "rapidocr", ["idx 2", "1", "2"])
                    w = vp.check_text((t.root / ch).read_text(encoding="utf-8"),
                                      ["idx 2", "1", "2"], ocr, {"settled": [], "kept": []},
                                      SYN_BASE_REGIONS)["windows"][0]
                    e = {"page": "1", **{k: w[k] for k in ("master", "reading", "before",
                                                           "after")}}
                    out, jout, crop = "01-one.json", "judge.json", vp.crop_id(w)
                elif kind == "equation":
                    line = "can be performed here x1."
                    edit_file(ch, "here.", "here $x_{1}$.")(t)
                    write(readings / "rapidocr" / "p002.json", json.dumps(
                        vp.synthetic_reading([SYN_LINES["2"][0], line], SYN_INDEX["2"])))
                    ocr = vp.load_readings(readings / "rapidocr", ["idx 2", "1", "2"])
                    text = (t.root / ch).read_text(encoding="utf-8")
                    none = {"readings": {}}
                    args = (none, ve.EMPTY_LEDGER, {"idx 2": "Chapter I", "1": "Chapter I",
                                                    "2": "Chapter I"})
                    it = ve.check_text(text, ["idx 2", "1", "2"], ocr, none, *args)["items"][0]
                    crop = it["crop"]
                    second = {"readings": {crop: {"latex": "x_{2}"}}}
                    write(readings / "equations.json", json.dumps(second))
                    f = next(f for f in ve.check_text(text, ["idx 2", "1", "2"], ocr, second,
                                                      *args)["fails"] if "item" in f)
                    e = {"page": "2", "kind": "inline", "tag": f["where"],
                         "master": f["master"], "reading": f["reading"]}
                    out, jout = "01-one.equations.json", "equations-judge.json"
                else:
                    table_tree(t, "0.229")
                    it = next(f["item"] for f in vt.check_table(
                        (t.root / ch).read_text(encoding="utf-8"), "1.1", syn_table_reading(),
                        {"settled": []})["fails"])
                    e = {"table": "1.1", **{k: it[k] for k in ("part", "where", "master",
                                                               "reading")}}
                    out, jout, crop = "01-one.tables.json", "tables-judge.json", it["crop"]
                led = {"settled": [{**e, **base_entry}]}
                if kind != "table":
                    led["kept"] = []
                write(ledger / out, json.dumps(led))
                if judged is None:
                    (readings / jout).unlink(missing_ok=True)
                    return
                write(readings / jout, json.dumps(
                    {"readings": {crop: {"lines": ["x"], "latex": "x"}} if judged else {}}))
            return go
        for kind in ("prose", "equation", "table"):
            regions = SYN_REGIONS if kind == "table" else SYN_BASE_REGIONS
            case(settle_by_agent(kind, False), unread, regions=regions)
            case(settle_by_agent(kind, None), unread, regions=regions)
            res = case(settle_by_agent(kind, True), None, absent=unread, regions=regions)
            must(not res["fails"], f"case 'judge-first {kind}': {res['fails']}")
        # Lists of tables and figures (SE-32): a list table in its section is not an orphan
        # table, but a list belongs in the front matter; without its section it is a table no
        # caption claims.
        lot = ("can be performed here.\n\n## LIST OF TABLES\n\n| NUMBER | DESCRIPTION | PAGE |\n"
               "|---|---|---|\n| 1.1 | Small | 2 |\n")
        case(edit_file(ch, "can be performed here.\n", lot), "[list] a list of tables or figures "
             "outside the front matter")
        case(edit_file(ch, "can be performed here.\n", lot), None,
             absent="a pipe table no TABLE caption claims")
        case(edit_file(ch, "can be performed here.\n", lot.replace("## LIST OF TABLES\n\n", "")),
             "a pipe table no TABLE caption claims")
        # Content no check reads.
        case(edit_file(ch, "here.", "here.\n\n```\nCALL PANEL\n```\n"), "[content] a code block")
        # Raw HTML, by CommonMark's shapes. (text put after "here", must it fail, where the
        # FAIL starts): every open and closing tag, comment, processing instruction and
        # declaration fails; a comparison, an autolink, a colon after a name and a code span
        # within one block pass. The ticks or dollars of a code span or formula never pair
        # across a blank line, so a tag between them still fails.
        html_cases = [
            (" <b>bold</b>.", True, "<b>"), (" <div>x</div>.", True, "<div>"),
            (" a <word> in brackets.", True, "<word>"), (" a <sub-total> here.", True, "<sub-"),
            (" a <canvas> here.", True, "<canvas"), (" an end </span> alone.", True, "</span>"),
            (" a <br/> break.", True, "<br/"), (" <!-- a note --> here.", True, "<!-- a"),
            (" <?php x ?> here.", True, "<?php"), (" <!DOCTYPE html> here.", True, "<!DOC"),
            (" <![CDATA[x]]> here.", True, "<![CDATA"),
            (" a stray ` tick\n\n<div>\n\nand ` tick.", True, "<div>"),
            (" costs $5\n\n<div>\n\nand $6.", True, "<div>"),
            (", x < y and z > w.", False, ""), (", see <https://example.org/a>.", False, ""),
            (", a <p:q> pair.", False, ""), (", `<b>` in code.", False, ""),
            (", ``a `<b>` b`` in code.", False, ""), (", a `<b>\nx` span.", False, ""),
            (", $a<b/2$ in maths.", False, ""),
            (" a ` <div> `` mix.", True, "<div>"),  # ticks of unequal runs never pair
            # An escaped tick or dollar opens nothing, and a tick after it still can (SE-34).
            (" a \\` <div> ` tick.", True, "<div>"), (" costs \\$5 <div> and $6.", True, "<div>"),
            (" a \\`` b ` <div> ` c.", True, "<div>"),
            (", \\\\`<b>` in code.", False, ""), (", `a\\` b, `<b>` in code.", False, ""),
            (", $$a<b/2$$ in maths.", False, ""), (", ``a `<b>` b.", False, ""),
            # At a line start a closing tag is HTML with no `>` (SE-34).
            ("\n\n</div foo>\n", True, "</div foo>"), ("\n\n</div\n", True, "</div\\n")]
        for snippet, bad, at in html_cases:
            go = edit_file(ch, "here.", "here" + snippet)
            if bad:
                case(go, f"[content] raw HTML '{at}")
            else:
                case(go, None, absent="raw HTML")
        # An escaped dollar does not close a formula: what follows it is still in the formula,
        # and what follows the formula is not (SE-34).
        for snippet, left in (("$a\\$ <b>$ x", "x"), ("$$a\\$$ <b>$$ x", "x"),
                              ("$a\\$ b$ <b> $6", "<b> $6")):
            must(html_view(snippet).lstrip() == left, f"html_view({snippet!r}) is wrong")
            must(len(html_view(snippet)) == len(snippet), "html_view() moved an offset")
        must(HTML_RAW.search("x </div"), "a closing tag at the end of the text is not HTML")
        case(edit_file(ch, "here.", "here ![F](../figures/none.png)."), "[content] image")
        # An image whose alt text holds brackets is still an image link (SE-30).
        case(edit_file(ch, "here.", "here ![Ref. [41]](../figures/none.png)."), "[content] image")
        # Files no check reads.
        case(put("thesis/notes.txt"), "thesis/notes.txt [coverage]")
        case(put("thesis/readings/rapidocr/p099.json", "{}"), "p099.json [coverage]")
        case(put("thesis/ledger/05-none.json", "{}"), "05-none.json [coverage]")
        # Accepted only when a check reads them, never by the shape of the name.
        case(put("thesis/readings/tables/table-1-1.json", "{}"), "table-1-1.json [coverage]")
        case(put("thesis/ledger/01-one.tables.json", "{}"), "01-one.tables.json [coverage]")
        case(put("thesis/readings/tables-judge.json", "{}"), "tables-judge.json [coverage]")
        case(put("thesis/readings/equations.json", "{}"), "equations.json [coverage]")
        case(put("thesis/readings/equations-judge.json", "{}"),
             "equations-judge.json [coverage]")
        case(put("thesis/readings/rapidocr/p003.json", "{}"), "p003.json [coverage]")
        case(put("thesis/readings/rapidocr/pi.json", "{}"), "pi.json [coverage]")
        case(put("thesis/ledger/02-two.json", "{}"), "02-two.json [coverage]")
        case(put("thesis/ledger/00-front.json", "{}"), "00-front.json [coverage]")
        case(put("figures/x.jpg"), "figures/x.jpg [coverage]")
        case(put("elements/a.svg"), "elements/a.svg [coverage]")
        case(put("elements/a.txt"), "elements/a.txt [coverage]")
        # The diagram and crop check: its FAIL lines reach the verdict.
        case(lambda t: None, "FAIL elements/m1.json",
             diagrams=lambda t: (["FAIL elements/m1.json [diagram x] model 1, scan 2"], "-"))
        # exit: a FAIL exits 1, a clean tree 0.
        for res, want_code in ((clean, 0), ({**clean, "fails": ["FAIL x"]}, 1)):
            with contextlib.redirect_stdout(io.StringIO()):
                code = report(res)
            must(code == want_code, f"case 'exit' exited {code}, not {want_code}")
        # The scan missing is exit 2, never a pass.
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = run(tree, legacy, False, diagrams=lambda t: (_ for _ in ()).throw(ScanMissing("x")))
        must(code == 2, f"case 'scan-missing' exited {code}, not 2")
    # The real ROADMAP.md and page map agree, and each real LEGACY pin matches its file.
    real = Tree(ROOT)
    chapters, _, f = coverage(real)
    must(not f and chapters, f"the real ROADMAP.md and page map disagree: {f}")
    # The prose tool's `--section` gives each file the same pages, dividers included (SE-31).
    for name, section, expected in chapters:
        must(vp.section_pages(section) == expected,
             f"validate_prose.py --section {section!r} and the coverage check disagree")
    must(sum(vp.unnumbered(p) for *_, e in chapters for p in e) == 17,
         "the real page map should give 17 unnumbered pages: the cover and 16 dividers")
    for name, digest in LEGACY.items():
        must((real.thesis / name).exists() and sha(real.thesis / name) == digest,
             f"thesis/{name} no longer matches its LEGACY pin: convert it and remove the entry")


def run(tree, legacy, complete, diagrams=real_diagrams):
    try:
        result = check_tree(tree, legacy, complete, diagrams)
    except ScanMissing as err:
        print(f"error: {err} is missing; run python tools/fetch_scan.py", file=sys.stderr)
        return 2
    return report(result)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--self-test", action="store_true", help="run only the self-test")
    ap.add_argument("--complete", action="store_true",
                    help="also fail every chapter file not written yet or still legacy")
    sp = ap.add_subparsers(dest="cmd")
    fx = sp.add_parser("fixtures", help="verified fixtures must pass, broken ones fail")
    fx.add_argument("--only", help="one case: " + ", ".join(FIXTURES) + ", optionally "
                                   ":PLANT (e.g. prose:S2); exits with its code")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    self_check()
    if args.self_test:
        print("self-test passed")
        return 0
    if args.cmd == "fixtures":
        try:
            return cmd_fixtures(args.only)
        except ScanMissing as err:
            print(f"error: {err} is missing; run python tools/fetch_scan.py", file=sys.stderr)
            return 2
    return run(Tree(ROOT), LEGACY, args.complete)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
