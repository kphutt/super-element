"""
review_sheet.py - one local HTML page for checking the readings an agent settled, against the scan.

    python tools/review_sheet.py thesis/ledger/04-applications.json     # every one in a ledger
    python tools/review_sheet.py --all --sample 30                      # 30 drawn from them all
    python tools/review_sheet.py --score review-answers.json            # count the answers
    python tools/review_sheet.py --self-test                            # needs no scan

A ledger entry marked `by: agent` is a disagreement between the transcription and a second
reading that an agent settled by looking at the scan. No person has confirmed it. The page shows
each one beside its place on the scan, with three buttons: right, wrong, unsure. The answers are
kept in the browser as you go, and "Save answers" writes them to a file, which --score reads.
Neither the page nor --score changes a ledger or marks anything as confirmed by a person.

--sample N draws N entries, always the same ones for the same --seed and the same ledgers, so a
person can estimate how often the agent was wrong without reading them all. The seed is on the
page and in the answers file. --score gives the share marked wrong, with a 95% range.

The page needs source/Peter-Thesis.pdf (python tools/fetch_scan.py) and tools/requirements.txt.
Nothing is written unless every entry chosen has its card and every card its picture: an entry
that matches no disagreement, or whose picture cannot be cut, stops the run (exit 1).

The ledgers of printer output (`*.listing.json`) are not shown: their entries sit on single
characters of a straightened sheet, which this page cannot cut out yet. --all leaves them out and
says how many agent-settled entries that is.
"""
import argparse
import base64
import contextlib
import hashlib
import html
import importlib.util
import io
import json
import math
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("validate", ROOT / "tools" / "validate.py")
val = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(val)
vp, ve, vt = val.vp, val.ve, val.vt

OUT = ROOT / "review"   # gitignored
ANSWERS = ("right", "wrong", "unsure")
MARGIN = 170            # scan pixels at 300 DPI shown above and below the spot, about three lines
AROUND = 120            # characters of the transcription shown either side of a prose spot
LISTING = ".listing.json"
KINDS = {"equations": "equation", "tables": "table"}


class SheetError(Exception):
    """An entry or a picture is missing, so no page is written."""


# ----------------------------------------------------------------------------
# Which entries, and where each one sits
# ----------------------------------------------------------------------------
def entry_id(ledger, entry):
    """Names one reading. Any edit to the entry changes it, so an old answer cannot be counted
    for a reading that has since changed."""
    key = json.dumps([ledger, entry], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def chosen(ledgers, sample=None, seed=1):
    """[(id, ledger name, entry)] of the agent-settled entries of {ledger name: ledger}, in
    ledger order; with sample, that many of them, drawn by a hash of the seed and the id."""
    out, seen = [], set()
    for name, ledger in ledgers.items():
        for e in ledger.get("settled", []):
            i = entry_id(name, e)
            if e["by"] == "agent" and i not in seen:  # guard: agent-only
                seen.add(i)
                out.append((i, name, e))
    if sample is None:
        return out
    order = sorted(out, key=lambda x: hashlib.sha256(f"{seed}:{x[0]}".encode()).hexdigest())
    drawn = {i for i, *_ in order[:sample]}
    return [x for x in out if x[0] in drawn]


def paired(items, settled):
    """[(place, its entry)] for the settled items: an item's own entry, unless twins of it (the
    same reading of a formula or words printed more than once on the page) are there. Then a
    place gets the twin whose evidence names its crop. Those go first, so that no other place
    takes one; the rest get the twins still free, in order."""
    def same(e):
        return {k: v for k, v in e.items() if k not in ("by", "evidence", "reason")}
    out, rest = [], []
    for it in items:
        if "settled" in it:
            twins = [e for e in settled if same(e) == same(it["settled"])]
            named = [e for e in twins if it.get("crop") and it["crop"] in e["evidence"]]
            if named:
                out.append((it, named[0]))
            else:
                rest.append((it, twins))
    for it, twins in rest:
        free = [e for e in twins if all(e != got for _, got in out)]
        out.append((it, (free or twins)[0]))
    return out


def named(folder, paths):
    """The file names of the ledgers at paths, which must all lie in folder: a page made from an
    edited copy elsewhere would show the committed ledger's readings instead."""
    for p in paths:
        if Path(p).resolve().parent != Path(folder).resolve():  # guard: other-folder
            raise SheetError(f"{p} is not in thesis/ledger/ of this clone")
    return [Path(p).name for p in paths]


def located(tree, name):
    """{entry as JSON: spot} for one ledger: where each settled entry sits on the scan.

    A spot is {pdf_index or crop, boxes, before, printed, after}. An entry the checks use but
    tie to no words of the reading (such as an equation number) has no boxes: the page shows its
    whole page or table. An entry that matches no disagreement raises SheetError."""
    stem, _, kind = Path(name).stem.partition(".")
    chapters, sections, fails = val.coverage(tree)
    expected = {Path(n).stem: pages for n, _, pages in chapters}.get(stem)
    path = tree.thesis / f"{stem}.md"
    if fails or expected is None or not path.exists():  # guard: no-chapter
        raise SheetError(f"{name}: no chapter file thesis/{stem}.md in ROADMAP.md")
    text = path.read_text(encoding="utf-8")
    ledger = json.loads((tree.thesis / "ledger" / name).read_text(encoding="utf-8"))
    listing = val.listing_pages(tree)
    text = val.split_listing(name, text, {p: names for p, names in listing.items() if p in expected})[0]
    ocr = val.page_readings(tree, expected, listing)
    spots, notes = {}, []

    def put(entry, **spot):
        spots.setdefault(json.dumps(entry, sort_keys=True), spot)

    if kind == "":
        res = vp.check_text(text, expected, ocr, ledger)
        notes = res["notes"]
        windows = [{**w, "crop": vp.crop_id(w)} for w in res["windows"] if "settled" in w]
        for w, e in paired(windows, ledger["settled"]):
            a, b = w["src"]
            put(e, pdf_index=w["reading_obj"]["pdf_index"], boxes=vp.crop_pieces(w),
                before=text[max(0, a - AROUND):a], printed=text[a:b],
                after=text[b:b + AROUND])
    elif kind == "equations":
        second = ve.load_json(tree.thesis / "readings" / "equations.json", {"readings": {}})
        res = ve.check_text(text, expected, ocr, second, {"readings": {}}, ledger, sections)
        notes = res["notes"]
        for it, e in paired(res["items"], ledger["settled"]):
            put(e, pdf_index=it["pdf_index"], boxes=[it["box"]], printed=it["tex"])
    elif kind == "tables":
        for number in {str(e.get("table")): None for e in ledger["settled"]}:
            held = vt.find_table(text, number)
            if held is None:  # guard: no-table
                raise SheetError(f"{name}: no TABLE {number} in thesis/{stem}.md")
            crop = vp.table_crop(number)
            rpath = tree.thesis.joinpath(*val.TABLE_READING_DIR, f"{crop}.json")
            reading = json.loads(rpath.read_text(encoding="utf-8")) if rpath.exists() else None
            res = vt.check_table(text, number, reading, ledger)
            notes = notes + res["notes"]
            rows = "\n".join([held["caption"], *(
                " | ".join(r) for r in [held["header"], *held["rows"]])])
            for it in res["items"]:
                if "settled" in it:
                    put(it["settled"], crop=crop, turn=reading.get("rotate", 0),
                        boxes=it["pieces"], printed=it["master"], table=rows)
    else:  # guard: ledger-kind
        raise SheetError(f"{name}: not a prose, equations or tables ledger")
    stale = [n for n in notes if n.startswith("stale ledger entry")]
    if stale:  # guard: stale
        raise SheetError(f"{name}: " + "; ".join(stale))
    for e in ledger["settled"]:
        # Only an equation-number entry has no place of its own. Any other entry still without
        # one, or with a wrong set of keys, matches nothing, and build() stops the run on it.
        if (e.get("kind") == "ocr-tag" and e.get("page") in ocr
                and set(e) == ve.LEDGER_SETTLED):  # guard: whole-page
            put(e, pdf_index=ocr[e["page"]]["pdf_index"], boxes=[], printed=e["master"])
    return spots


# ----------------------------------------------------------------------------
# Pictures
# ----------------------------------------------------------------------------
def _png(img):
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def pictures(tree):
    """A function from a spot to its PNGs: [close-up, strip of the page or whole
    table], or [whole page]."""
    import pymupdf
    from PIL import Image, ImageDraw
    if not vp.PDF.exists():  # guard: no-scan
        raise SheetError("no scan at source/Peter-Thesis.pdf: run python tools/fetch_scan.py")
    doc = pymupdf.open(vp.PDF)
    held = {}

    def page_of(spot):
        key = spot.get("crop") or spot["pdf_index"]
        if key not in held:
            held.clear()
            if "crop" in spot:
                path = tree.figures / f"{spot['crop']}.png"
                if not path.exists():  # guard: no-crop-file
                    raise SheetError(f"no picture figures/{spot['crop']}.png")
                held[key] = vt.upright(Image.open(path), spot["turn"]).convert("L")
            else:
                pix = doc[key].get_pixmap(dpi=vp.DPI, colorspace=pymupdf.csGRAY)
                held[key] = Image.frombytes("L", (pix.width, pix.height), pix.samples)
        return held[key]

    def cut(spot):
        page = page_of(spot)
        if not spot["boxes"]:
            whole = page.copy()
            whole.thumbnail((1600, 2200))
            return [_png(whole)]
        x0, y0 = (min(b[k] for b in spot["boxes"]) for k in (0, 1))
        x1, y1 = (max(b[k] for b in spot["boxes"]) for k in (2, 3))
        near = page.crop((max(0, x0 - 90), max(0, y0 - 30), min(page.width, x1 + 90),
                          min(page.height, y1 + 30)))
        # A table is shown whole: the check can pair an entry with the wrong piece of the reading,
        # and its words may stand far from the box.
        top, end = (0, page.height) if "crop" in spot else (
            max(0, y0 - MARGIN), min(page.height, y1 + MARGIN))
        strip = page.crop((0, top, page.width, end)).convert("RGB")
        draw = ImageDraw.Draw(strip)
        for a, b, c, d in spot["boxes"]:
            draw.rectangle((a - 9, b - top - 9, c + 9, d - top + 9), outline=(200, 30, 30),
                           width=4)
        return [_png(near), _png(strip.quantize(32))]
    return cut


# ----------------------------------------------------------------------------
# The page
# ----------------------------------------------------------------------------
STYLE = """
body{font:17px/1.45 system-ui,sans-serif;margin:0 auto;max-width:900px;padding:12px;color:#1b1b1b;
background:#f4f4f2}
section{background:#fff;border:1px solid #ccc;border-radius:8px;padding:12px;margin:0 0 20px}
section.done{border-left:8px solid #35633f}
h2{font-size:16px;margin:0 0 8px}
img{display:block;max-width:100%;margin:8px 0;border:1px solid #ddd}
.text{font-family:ui-monospace,Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
mark{background:#ffe08a}
.answers{display:flex;gap:8px;margin:10px 0}
.answers button{flex:1;padding:14px 4px;font-size:17px;border:1px solid #888;border-radius:6px;
background:#fff;color:#1b1b1b}
.answers button[aria-pressed=true]{background:#1f4f7a;color:#fff}
input{width:100%;box-sizing:border-box;font-size:16px;padding:8px}
footer{position:sticky;bottom:0;background:#f4f4f2;padding:10px 0}
#save{font-size:17px;padding:12px 18px}
"""
SCRIPT = """
const sheet = JSON.parse(document.getElementById('sheet').textContent);
const key = 'review-sheet-' + sheet.sheet;
let state = {};
try { state = JSON.parse(localStorage.getItem(key)) || {}; } catch (e) {}
function show() {
  let n = 0;
  for (const card of document.querySelectorAll('section[data-id]')) {
    const got = state[card.dataset.id] || {};
    if (got.answer) n++;
    card.classList.toggle('done', !!got.answer);
    for (const b of card.querySelectorAll('button'))
      b.setAttribute('aria-pressed', String(b.value === got.answer));
  }
  document.getElementById('count').textContent = n + ' of ' + sheet.entries.length + ' answered';
}
function keep() {
  try { localStorage.setItem(key, JSON.stringify(state)); } catch (e) {}
  show();
}
for (const card of document.querySelectorAll('section[data-id]')) {
  const id = card.dataset.id, note = card.querySelector('input');
  note.value = (state[id] || {}).note || '';
  note.addEventListener('input', () => {
    state[id] = Object.assign({}, state[id], {note: note.value}); keep(); });
  for (const b of card.querySelectorAll('button'))
    b.addEventListener('click', () => {
      state[id] = Object.assign({}, state[id], {answer: b.value}); keep(); });
}
document.getElementById('save').addEventListener('click', () => {
  const out = Object.assign({}, sheet, {answers: state});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)],
                                        {type: 'application/json'}));
  a.download = 'review-answers-' + sheet.sheet + '.json';
  a.click();
});
show();
"""


def where_of(name, e):
    stem, _, kind = Path(name).stem.partition(".")
    if "table" in e:
        place = f"TABLE {e['table']}, {e['part']}, {e['where']}"
    else:
        place = f"p. {e['page']}" + (f", {KINDS[kind]}" if kind else "")
    return f"{stem}, {place}"


# What the transcription or its check writes differently from the page, by kind of entry. A
# reader told nothing about it would mark a right entry wrong.
WRITTEN = {
    "prose": ("A word split at a line end is joined, maths is written in LaTeX ($k_v$ is a k with "
              "a small v below the line, $10^4$ is 10 with a raised 4), and # | and <!-- --> mark "
              "headings, tables and pages: none of these is an error."),
    "equation": ("It is written in LaTeX: k_v is a k with a small v below the line, 10^4 is 10 "
                 "with a raised 4, and an equation's number is its \\tag. A symbol cut off by the "
                 "box's edge is not an error if the wider picture has it, and a stop or comma "
                 "after the formula belongs to its sentence and is left out. The highlight holds "
                 "this formula only: words, units, brackets or another formula beside it in the "
                 "box are not missing."),
    "table": ("Its spaces and a line-end hyphen may be left out, it may start or stop inside a "
              "word, a small lowered letter may stand on the line, and a heading over several "
              "columns is repeated in each: none of these is an error."),
}
# Many entries turn on a mark that only the other reading has, so asking about the words alone
# would count a dropped stop as right.
LEFT_OUT = ("Answer Wrong too if the scan prints a mark there that the transcription leaves out, "
            "such as a stop, comma or hyphen. A speck, a pen mark or the row of dots in a list is "
            "not one. ")


def question(e, spot):
    """What the card asks. Each kind of entry needs its own words: the reader sees a picture and
    a transcription in the check's own form, and an empty one means that the other reading found
    something there that the check could match to nothing."""
    printed = (spot["printed"] or "").strip()
    if e.get("kind") == "ocr-tag":
        return (f"Which displayed equations on this page have a number? The transcription has "
                f"{printed or 'none'}, and the other reading has {e['reading'] or 'none'}. Is the "
                "transcription right? A number inside a sentence, such as one after Eq. or "
                "Section, is not an equation's own.")
    kind = "table" if "table" in spot else "equation" if e.get("kind") else "prose"
    if printed and kind == "table":
        # The check can pair an entry with the wrong piece of the reading, or join words that the
        # table prints apart, so neither the red box nor the note proves where the words stand.
        return ("Does the scan print the highlighted words where the table above has them? The "
                "red box and the note say where the check looked, which can be the wrong spot: "
                "if the words are not there, look for them in the whole picture. They may come "
                "from different places, with others between them left out. " + LEFT_OUT +
                WRITTEN["table"])
    if printed:
        return "Does the scan print the highlighted text? " + LEFT_OUT + WRITTEN[kind]
    if kind == "table":
        return ("Is anything printed in the box that the table above is missing? If not, answer "
                "Right. A heading or label that the table has anywhere is not missing.")
    return ("Is anything printed in the box that the transcription is missing? If not, answer "
            "Right. A page number, a speck or pen mark, the row of dots in a list, the words of a "
            "figure or table, or a character that the text beside it already has, is not "
            "missing.")


def card(n, i, name, e, spot, pngs):
    esc = html.escape
    printed = spot["printed"] or ""
    shown = f"<mark>{esc(printed)}</mark>" if printed.strip() else "<mark>(nothing here)</mark>"
    images = "".join(
        f'<img alt="the scan" src="data:image/png;base64,{base64.b64encode(p).decode()}">'
        for p in pngs)
    note = ""
    if "table" in spot:
        if printed.strip():
            note = (f'<p>The entry is about:</p><p class="text">{shown}</p>'
                    f'<p>The place: {esc(e["evidence"])}</p>')
        shown = esc(spot["table"])
    hint = "" if spot["boxes"] else "<p>The exact spot is not recorded, so this is all of it.</p>"
    buttons = "".join(f'<button type="button" value="{a}">{a.capitalize()}</button>'
                      for a in ANSWERS)
    return (f'<section data-id="{i}"><h2>{n}. {esc(where_of(name, e))}</h2>{hint}{images}'
            f'<p>The transcription says:</p><p class="text">{esc(spot.get("before", ""))}{shown}'
            f'{esc(spot.get("after", ""))}</p>{note}<p>{esc(question(e, spot))}</p>'
            f'<div class="answers">{buttons}</div>'
            '<input aria-label="Note" placeholder="Note, such as what the scan shows">'
            f'<details><summary>What the other reading and the agent said</summary>'
            f'<p>Other reading:</p><p class="text">{esc(str(e["reading"])) or "(nothing)"}</p>'
            f'<p>Agent: {esc(e["evidence"])}</p></details></section>\n')


def sheet_id(data):
    """Names one page by all it was made from, so a file that lost or changed any of it shows."""
    held = [data[k] for k in ("seed", "drawn_from", "ledgers", "entries")]
    return hashlib.sha256(json.dumps(held).encode()).hexdigest()[:12]


def build(entries, spots, cut, seed=None, of=None):
    """The page for entries [(id, ledger name, entry)]. spots: {ledger name: located()};
    cut: a function from a spot to its PNGs. Raises SheetError on a missing entry or picture."""
    cards = []
    for n, (i, name, e) in enumerate(entries, 1):
        spot = spots[name].get(json.dumps(e, sort_keys=True))
        if spot is None:  # guard: no-spot
            raise SheetError(f"{where_of(name, e)}: the entry matches nothing on the scan")
        pngs = cut(spot)
        if not all(pngs):  # guard: no-picture (page_gaps catches a card with none at all)
            raise SheetError(f"{where_of(name, e)}: no picture of the scan")
        cards.append(card(n, i, name, e, spot, pngs))
    ids = [i for i, *_ in entries]
    data = {"seed": seed, "drawn_from": of,
            "ledgers": sorted({name for _, name, _ in entries}), "entries": ids}
    data["sheet"] = sheet_id(data)
    drawn = (f"A sample of {len(ids)} from {of}, seed {seed}." if seed is not None
             else f"All {len(ids)}.")
    blob = json.dumps(data).replace("<", "\\u003c")
    page = ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Check the readings</title><style>{STYLE}</style></head><body>\n"
            "<h1>Check the readings</h1>\n"
            f"<p>{drawn} An agent settled each of these by looking at the scan; no person has "
            "confirmed them. The transcription keeps the author's own spelling and errors, so a "
            "printed mistake that is copied exactly is right. The red box marks the "
            "spot.</p>\n" + "".join(cards) +
            '<footer><span id="count"></span> <button type="button" id="save">Save answers'
            "</button></footer>\n"
            f'<script type="application/json" id="sheet">{blob}</script>\n'
            f"<script>{SCRIPT}</script>\n</body></html>\n")
    missing = page_gaps(page, ids)
    if missing:  # guard: gaps
        raise SheetError("; ".join(missing))
    return page


def page_gaps(page, ids):
    """What the finished page lacks: each entry must have one card, holding a picture."""
    held = {}
    for i, body in re.findall(r'(?s)<section data-id="([0-9a-f]+)">(.*?)</section>', page):
        held.setdefault(i, []).append(body)
    out = []
    for i in ids:
        bodies = held.get(i, [])
        if len(bodies) != 1:  # guard: gap-entry
            out.append(f"entry {i} has {len(bodies)} cards")
        elif not re.search(r'src="data:image/png;base64,[A-Za-z0-9+/=]+"', bodies[0]):
            out.append(f"entry {i} has no picture")  # guard: gap-picture
    return out


# ----------------------------------------------------------------------------
# Counting the answers
# ----------------------------------------------------------------------------
def wilson(k, n, z=1.96):
    """The 95% Wilson score interval for k of n."""
    p, d = k / n, 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def score(data, ledgers):
    """([line], exit status) for an answers file against the ledgers as they are now."""
    known = {i: where_of(name, e) for i, name, e in chosen(ledgers)}
    answers = data["answers"]
    lines, problems, count = [], [], dict.fromkeys(ANSWERS, 0)
    for i in data["entries"]:
        got = answers.get(i, {})
        if i not in known:  # guard: score-changed
            problems.append(f"entry {i} is no longer in the ledgers as it was shown")
        elif got.get("answer") not in ANSWERS:  # guard: score-unanswered
            problems.append(f"not answered: {known[i]}")
        else:
            count[got["answer"]] += 1
            if got["answer"] != "right":
                note = f": {got['note']}" if got.get("note") else ""
                lines.append(f"{got['answer']}: {known[i]}{note}")
    lines.append(", ".join(f"{count[a]} {a}" for a in ANSWERS) + f", of {len(data['entries'])}")
    sure = count["right"] + count["wrong"]
    if sure and not problems:
        lo, hi = wilson(count["wrong"], sure)
        lines.append(f"wrong: {count['wrong']} of the {sure} answered right or wrong, "
                     f"{count['wrong'] / sure:.0%}" +
                     (f" (95% range {lo:.0%} to {hi:.0%}, sample of {len(data['entries'])} from "
                      f"{data['drawn_from']}, seed {data['seed']})"
                      if len(data["entries"]) < data["drawn_from"] else ""))
    return lines + [f"MISSING {p}" for p in problems], 1 if problems else 0


# ----------------------------------------------------------------------------
# Self-test: synthetic ledgers and pictures, no scan
# ----------------------------------------------------------------------------
def self_check():
    def must(cond, msg):
        if not cond:
            sys.exit(f"self-test FAILED: {msg}")

    def refuses(fn, words):
        try:
            fn()
        except SheetError as err:
            return words in str(err)
        return False

    def entry(k, by="agent"):
        return {"page": str(k), "master": f"m{k}", "reading": "r<b>", "before": "", "after": "",
                "scan": "master", "by": by, "evidence": "seen", "reason": "why"}

    def spot(**kw):
        return {"pdf_index": 0, "boxes": [[0, 0, 5, 5]], "printed": "a < b", "before": "x<y",
                "after": "y>z", **kw}

    ledgers = {"01-one.json": {"settled": [entry(k) for k in range(40)]
                               + [entry(90, "blind judge"), entry(91, "person"), entry(0)]}}
    every = chosen(ledgers)
    must(len(every) == 40, "only agent-settled entries are chosen, a repeated one once")
    a, b = chosen(ledgers, 30, 1), chosen(ledgers, 30, 1)
    must(a == b and len({i for i, *_ in a}) == 30, "a seed draws the same 30 entries each time")
    must(a != chosen(ledgers, 30, 2), "another seed draws others")
    must([x for x in every if x in a] == a, "a sample keeps the ledger's order")
    must(chosen(ledgers, 99) == every, "a sample larger than the ledger is all of it")
    must(entry_id("a", entry(1)) != entry_id("b", entry(1)), "the ledger's name is in the id")

    spots = {"01-one.json": {json.dumps(e, sort_keys=True): spot() for _, _, e in every}}
    page = build(a, spots, lambda s: [b"png"], seed=1, of=40)
    ids = [i for i, *_ in a]
    must(page.count("<section data-id=") == 30 and "seed 1." in page, "30 cards and the seed")
    must(all(x in page for x in ("a &lt; b", "r&lt;b&gt;", "x&lt;y", "y&gt;z")),
         "the readings are escaped")
    must('name="viewport"' in page, "the page fits a phone")
    blob = json.loads(re.search(r'(?s)id="sheet">(.*?)</script>', page).group(1))
    must(blob["entries"] == ids and blob["seed"] == 1 and blob["drawn_from"] == 40,
         "the answers file names the entries, the seed and the ledger's size")
    must(blob["sheet"] != json.loads(re.search(r'(?s)id="sheet">(.*?)</script>', build(
        a, spots, lambda s: [b"png"], seed=2, of=40)).group(1))["sheet"],
         "answers for another draw are kept apart")
    must("All 40." in build(every, spots, lambda s: [b"png"]), "a page of every entry says so")
    full = card(7, "ab", "01-<one>.json", {**entry(1), "evidence": "a < blot", "reading": ""},
                spot(), [b"p", b"q"])
    must("<h2>7. 01-&lt;one&gt;, p. 1" in full and "Agent: a &lt; blot<" in full
         and "(nothing)" in full and full.count("<img ") == 2
         and re.findall(r'<button type="button" value="(\w+)"', full) == list(ANSWERS),
         f"a card has its number, place, pictures, both readings and the answers, escaped: {full}")
    must(where_of("01-one.equations.json", entry(1)) == "01-one, p. 1, equation"
         and where_of("01-one.tables.json", {"table": "1.1", "part": "body", "where": "row 2"})
         == "01-one, TABLE 1.1, body, row 2", "a formula and a table entry say where they are")
    empty, full = (card(1, "ab", "01-one.json", entry(1), spot(printed=x), [b"p"])
                   for x in (" ", "a"))
    must("row of dots" in empty and "figure or table" in empty and "speck" in empty,
         "an empty reading's question names what is left out on purpose")
    must("(nothing here)" in empty and "transcription is missing?" in empty
         and "highlighted text?" not in empty,
         "an empty reading asks whether something printed was left out")
    must("highlighted text?" in full and "is missing?" not in full,
         "a reading with text asks whether the scan prints it")
    empty = card(1, "ab", "01-one.tables.json", entry(1),
                 spot(printed="", table="a<b | 7"), [b"p"])
    must("a&lt;b | 7" in empty and "table above is missing?" in empty and "nothing here" not in empty,
         "an empty table entry shows the table and asks about it")
    must("The place:" not in empty, "an empty table entry has no words to place")
    for boxes in ([], spot()["boxes"]):
        full = card(1, "ab", "01-one.tables.json",
                    {**entry(1), "evidence": "the 7 <under> a blot"},
                    spot(printed="7", table="a<b | 7", boxes=boxes), [b"p"])
        must("a&lt;b | 7" in full and "<mark>7</mark>" in full
             and "The place: the 7 &lt;under&gt; a blot" in full and "can be the wrong spot" in full,
             "a table entry with text shows the table and the place, with a red box or without")
    for x, has in (("(2.1)", "(2.1)"), ("", "none"), (None, "none")):
        for reading in ("(2.2)", ""):
            ask = question({"kind": "ocr-tag", "reading": reading}, spot(printed=x, boxes=[]))
            must(f"transcription has {has}, and the other reading has {reading or 'none'}." in ask
                 and "highlighted" not in ask and "in the box" not in ask,
                 f"an equation-number entry names both readings' numbers: {ask}")
    shown = card(1, "ab", "01-one.equations.json", {**entry(1), "kind": "ocr-tag"},
                 spot(printed="", boxes=[]), [b"p"])
    must("other reading has r&lt;b&gt;." in shown, "the question is on the card, escaped")
    # Each kind says what its transcription writes differently from the page.
    for e, s, kind in (({}, {}, "prose"), ({"kind": "inline"}, {}, "equation"),
                       ({"part": "header"}, {"table": "7"}, "table"),
                       ({"part": "label"}, {"table": "7", "boxes": []}, "table")):
        ask = question({**entry(1), **e}, spot(**s))
        must([k for k, v in WRITTEN.items() if v in ask] == [kind], f"{kind} entry asks: {ask}")
        must(LEFT_OUT in ask, f"{kind} entry asks about a mark left out: {ask}")
        must(("beside it in the box are not missing" in ask) == (kind == "equation"),
             f"only an equation's box holds more than the entry shows: {ask}")
    # One formula printed more than once on a page: each place gets its own entry.
    twins = [{**entry(1), "evidence": x, "reason": x}
             for x in ("crop aa", "crop bb", "seen", "also seen")]
    other = {**entry(2), "evidence": "crop aa"}
    places = [{"settled": twins[3], "crop": c} for c in ("cc", "bb", None, "aa", "dd")]
    got = paired(places + [{"crop": "aa"}], [other] + twins)
    must({it["crop"]: e["evidence"] for it, e in got} == {
        "aa": "crop aa", "bb": "crop bb", "cc": "seen", None: "also seen", "dd": "crop aa"},
        f"each place gets its own entry, the named ones first: {got}")
    must("exact spot" in card(1, "ab", "01-one.json", entry(1), spot(boxes=[]), [b"p"]),
         "an entry with no spot says so")
    # A missing entry: no spot for it, or no card on the finished page.
    gone = {"01-one.json": dict(list(spots["01-one.json"].items())[1:])}
    must(refuses(lambda: build(every, gone, lambda s: [b"png"]), "matches nothing"),
         "an entry with no spot stops the page")
    must(page_gaps(page, ids) == [], "a whole page has no gaps")
    must(page_gaps(page, ids + ["feed"]) == ["entry feed has 0 cards"], "a missing card is named")
    # A missing crop: none cut, an empty one, or a card that lost its picture.
    for pngs in ([], [b""], [b"png", b""]):
        must(refuses(lambda pngs=pngs: build(every, spots, lambda s: pngs), "no picture"),
             f"pictures {pngs} stop the page")
    bare = re.sub(r'<img alt="the scan"[^>]*>', "", page, count=1)
    must(page_gaps(bare, ids) == [f"entry {ids[0]} has no picture"], "a lost picture is named")

    odd = build([("ab", "a</script>.json", entry(1))],
                {"a</script>.json": {json.dumps(entry(1), sort_keys=True): spot()}},
                lambda s: [b"png"])
    must(odd.count("</script>") == page.count("</script>"), "the page's data cannot end its block")
    must(refuses(lambda: named("thesis/ledger", ["copy/01-one.json"]), "is not in thesis/ledger/")
         and named("thesis/ledger", ["thesis/ledger/01-one.json"]) == ["01-one.json"],
         "a ledger in another folder stops the run")

    # Finding the entries, on the synthetic tree tools/validate.py's own self-test uses.
    with tempfile.TemporaryDirectory() as tmp:
        tree = val.build_tree(tmp)
        md = tree.thesis / "01-one.md"
        val.write(md, md.read_text(encoding="utf-8").replace("versatile", "versatiIe"))
        regions = {"crops": {}, "models": {}}
        ocr = vp.load_readings(tree.thesis.joinpath(*val.READING_DIR), ["idx 2", "1", "2"])
        w, = vp.check_text(md.read_text(encoding="utf-8"), ["idx 2", "1", "2"], ocr,
                           {"settled": [], "kept": []}, regions)["windows"]
        e = {**entry(1), **{k: w[k] for k in ("master", "reading", "before", "after")}}
        lpath = tree.thesis / "ledger" / "01-one.json"
        val.write(lpath, json.dumps({"settled": [e], "kept": []}))
        got = located(tree, "01-one.json")[json.dumps(e, sort_keys=True)]
        index = ocr[e["page"]]["pdf_index"]
        must(got["printed"] == "versatiIe" and got["pdf_index"] == index
             and got["boxes"] == vp.crop_pieces(w) and got["before"].endswith("is a "),
             f"a settled entry is found with its words and its boxes: {got}")
        said = md.read_text(encoding="utf-8")
        at = said.index("versatiIe")
        must(got["before"] and AROUND >= 100 and got["before"] == said[max(0, at - AROUND):at]
             and got["after"] == said[at + 9:at + 9 + AROUND],
             f"the text beside a spot is long enough to show a formula whole: {got}")
        val.write(lpath, json.dumps({"settled": [{**e, "master": "x"}], "kept": []}))
        must(refuses(lambda: located(tree, "01-one.json"), "stale"), "a stale entry stops the run")
        # Prose twins, as for the equations below: each gets the window its evidence names.
        pair = [{**e, "evidence": f"crop {x}"} for x in ("aa", "bb")]
        val.write(lpath, json.dumps({"settled": pair, "kept": []}))
        real = vp.check_text, vp.crop_id, vp.crop_pieces
        vp.check_text = lambda *a: {"notes": [], "windows": [
            {**w, "settled": pair[1], "at": x} for x in ("bb", "aa")] + [w]}
        vp.crop_id, vp.crop_pieces = lambda w: w["at"], lambda w: [w["at"]]
        try:
            got = located(tree, "01-one.json")
        finally:
            vp.check_text, vp.crop_id, vp.crop_pieces = real
        must([got[json.dumps(x, sort_keys=True)]["boxes"] for x in pair] == [["aa"], ["bb"]],
             f"words settled twice on a page are shown at both places: {got}")
        # In a chapter with listing pages, the listing's code is not read as prose.
        whole, plain = md.read_text(encoding="utf-8"), tree.page_map.read_text(encoding="utf-8")
        pmap = json.loads(plain)
        next(p for p in pmap["pages"] if p["printed"] == "2")["kind"] = "rotated_listing"
        val.write(tree.page_map, json.dumps(pmap))
        val.write(md, whole.split("<!-- page 2 -->")[0] + "<!-- page 2 -->\n\n"
                  "```fortran 2L\nPANE   1 CODE\n```\n\n```fortran 2R\nPANE   2 CODE\n```\n")
        val.write(lpath, json.dumps({"settled": [e], "kept": []}))
        real, seen = vp.check_text, []
        vp.check_text = lambda *a: seen.append(real(*a)) or seen[-1]
        try:
            got = located(tree, "01-one.json")
        finally:
            vp.check_text = real
        must(list(got) == [json.dumps(e, sort_keys=True)] and not seen[0]["fails"],
             f"a chapter's listing is not read as prose: {seen[0]['fails']}")
        val.write(tree.page_map, plain)
        val.write(md, whole)
        must(refuses(lambda: located(tree, "09-none.json"), "no chapter file"),
             "a ledger with no chapter stops the run")
        moved = md.rename(tree.thesis / "away.md")
        must(refuses(lambda: located(tree, "01-one.json"), "no chapter file"),
             "a chapter file that is gone stops the run")
        moved.rename(md)
        real, val.coverage = val.coverage, lambda tree: (*real(tree)[:2], ["a bad page map"])
        try:
            must(refuses(lambda: located(tree, "01-one.json"), "no chapter file"),
                 "a chapter list that does not check out stops the run")
        finally:
            val.coverage = real
        # The equation check ties both places to the last twin; each still gets its own box.
        pair = [{**entry(1), "evidence": f"crop {x}"} for x in ("aa", "bb")]
        val.write(tree.thesis / "ledger" / "01-one.equations.json", json.dumps({"settled": pair}))
        items = [{"settled": pair[1], "crop": x, "pdf_index": 9, "box": [n], "tex": "k"}
                 for n, x in enumerate(("aa", "bb"))]
        note = ["stale ledger entry p. 1: matches no disagreement"]
        real, ve.check_text = ve.check_text, lambda *a: {"notes": [], "items": items}
        try:
            got = located(tree, "01-one.equations.json")
            ve.check_text = lambda *a: {"notes": note, "items": items}
            must(refuses(lambda: located(tree, "01-one.equations.json"), "stale"),
                 "a stale equation entry stops the run")
        finally:
            ve.check_text = real
        must([got[json.dumps(e, sort_keys=True)]["boxes"] for e in pair] == [[[0]], [[1]]],
             f"a formula printed twice is shown at both places: {got}")
        must(all((s["pdf_index"], s["printed"]) == (9, "k") for s in got.values()),
             f"a formula is shown on its own page: {got}")
        # An entry the check uses but ties to no place, such as an equation number.
        tag = {**entry(1), "kind": "ocr-tag", "tag": "-"}
        del tag["before"], tag["after"]
        val.write(tree.thesis / "ledger" / "01-one.equations.json",
                  json.dumps({"settled": [tag, {**tag, "page": "99"}, {**tag, "note": "x"},
                                          {k: v for k, v in tag.items() if k != "reason"},
                                          {**tag, "kind": "inline"}]}))
        ve.check_text = lambda *a: {"notes": [], "items": []}
        try:
            got = located(tree, "01-one.equations.json")
        finally:
            ve.check_text = real
        must(list(got) == [json.dumps(tag, sort_keys=True)],
             f"any other entry that matches nothing gets no place: {got}")
        got = got[json.dumps(tag, sort_keys=True)]
        must(got == {"pdf_index": index, "boxes": [], "printed": "m1"},
             f"an entry with no place is shown with its whole page: {got}")
        # A table entry carries the table's own rows, for the card of an empty label.
        val.write(md, "TABLE 1.1  X\n\n| Node | F |\n|---|---|\n| 7 | 8.5 |\n")
        e = {**entry(1), "table": "1.1"}
        del e["page"]
        val.write(tree.thesis / "ledger" / "01-one.tables.json", json.dumps({"settled": [e]}))
        val.write(tree.thesis.joinpath(*val.TABLE_READING_DIR, "table-1-1.json"), '{"rotate": 90}')
        real, vt.check_table = vt.check_table, lambda *a: {
            "notes": [], "items": [{"settled": e, "pieces": [[1]], "master": ""}]}
        try:
            got = located(tree, "01-one.tables.json")[json.dumps(e, sort_keys=True)]
            vt.check_table = lambda *a: {"notes": note, "items": []}
            must(refuses(lambda: located(tree, "01-one.tables.json"), "stale"),
                 "a stale table entry stops the run")
        finally:
            vt.check_table = real
        must(got["table"] == "TABLE 1.1  X\nNode | F\n7 | 8.5" and got["boxes"] == [[1]]
             and got["turn"] == 90,
             f"a table entry carries its table: {got}")
        for lost in ({**e, "table": "9.9"}, {k: v for k, v in e.items() if k != "table"}):
            val.write(tree.thesis / "ledger" / "01-one.tables.json",
                      json.dumps({"settled": [lost]}))
            must(refuses(lambda: located(tree, "01-one.tables.json"),
                         f"no TABLE {lost.get('table')} in thesis/01-one.md"),
                 "an entry whose table is gone stops the run")
        val.write(tree.thesis / "ledger" / "01-one.odd.json", json.dumps({"settled": []}))
        must(refuses(lambda: located(tree, "01-one.odd.json"), "not a prose"),
             "an unknown ledger kind stops the run")

        # The command itself, from the arguments to the saved page and the count.
        val.write(md, "<!-- page idx 2 -->\n<!-- page 1 -->\n<!-- page 2 -->\n")
        folder, page_file = tree.thesis / "ledger", Path(tmp) / "new" / "sheet.html"
        for p in folder.glob("*.json"):
            p.unlink()
        two = [entry(1), entry(2)]
        val.write(folder / "01-one.json", json.dumps({"settled": two}))
        val.write(folder / "02-none.json", json.dumps({"settled": []}))
        val.write(Path(tmp) / "01-one.json", json.dumps({"settled": two}))

        def command(*argv):
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                code = run(parser().parse_args([str(a) for a in argv]), tree,
                           lambda tree, name: {json.dumps(x, sort_keys=True): spot() for x in two},
                           lambda tree: lambda s: [b"png"])
            return code, said.getvalue()
        for argv, want in (((Path(tmp) / "01-one.json",), "is not in thesis/ledger/"),
                           ((folder / "09-none.json",), "no ledger thesis/ledger/09-none.json"),
                           ((folder / "02-none.json",), "no agent-settled entries in 02-none.json"),
                           ((), "name a ledger, or use --all"),
                           (("--all", folder / "01-one.json"), "only one of them"),
                           (("--score", Path(tmp) / "none.json", "--all"), "only one of them"),
                           (("--score", Path(tmp) / "none.json", folder / "01-one.json"),
                            "only one of them"),
                           (("--score", Path(tmp) / "none.json"), "leave them out"),
                           (("--all", "--seed", 5), "give --sample too"),
                           (("--all", "--sample", 0), "--sample takes a number above 0")):
            code, said = command(*argv, "--out", page_file)
            must(code == 1 and "ERROR " in said and want in said and not page_file.exists(),
                 f"{argv} stops the run and writes nothing: {code}, {said}")
        for argv, count, seed, stem in (
                (("--all",), 2, None, "all"),
                (("--all", "--sample", 1, "--seed", 5), 1, 5, "all-sample1-seed5"),
                (("--all", "--sample", 2), 2, 1, "all-sample2-seed1"),
                ((folder / "01-one.json", folder / "02-none.json"), 2, None, "01-one+02-none")):
            code, said = command(*argv, "--out", page_file)
            data = json.loads(re.search(r'(?s)id="sheet">(.*?)</script>',
                                        page_file.read_text(encoding="utf-8")).group(1))
            must(code == 0 and f"wrote {count} readings to {page_file}" in said
                 and len(data["entries"]) == count and data["drawn_from"] == 2
                 and data["seed"] == seed and (seed is None or data["entries"] == [
                     i for i, *_ in chosen({"01-one.json": {"settled": two}}, count, seed)]),
                 f"{argv} writes its page: {code}, {said}")
            args = parser().parse_args([str(a) for a in argv])
            args.seed = args.seed or 1
            must(out_file(args, ["01-one.json", "02-none.json"]) == OUT / f"{stem}.html",
                 f"{argv} names its page {stem}.html")
        # A listing ledger is left out of --all, and said to be; named itself, it is refused.
        listing = folder / "01-one.listing.json"
        val.write(listing, json.dumps({"settled": [
            {"half": "3L", "column": n, "by": by} for n, by in enumerate(
                ("agent", "agent", "blind judge"))]}))
        code, said = command("--all", "--out", page_file)
        must(code == 0 and "NOTE left out 01-one.listing.json: 2 agent-settled entries" in said
             and "wrote 2 readings" in said and said.count("NOTE") == 1,
             f"--all leaves a listing ledger out and says so: {code}, {said}")
        must(refuses(lambda: located(tree, listing.name), "not a prose"),
             "a listing ledger named itself stops the run")
        listing.unlink()
        many = [f"{k:02}-a-long-chapter-name.equations.json" for k in range(20)]
        short = [out_file(parser().parse_args(m), m).name for m in (many, many[1:], many[:-1])]
        must(all(len(x) < 60 for x in short) and short[0].startswith("20-ledgers-")
             and len({x.split("-")[2] for x in short}) == 3, f"a long file name is cut: {short}")
        code, said = command("--all", "--out", tmp)
        must(code == 1 and "ERROR cannot write" in said, f"a page that cannot be saved: {said}")
        data["answers"] = {i: {"answer": "right"} for i in data["entries"]}
        val.write(Path(tmp) / "answers.json", json.dumps(data))
        code, said = command("--score", Path(tmp) / "answers.json")
        must(code == 0 and "2 right, 0 wrong, 0 unsure, of 2" in said, f"saved answers: {said}")
        del data["answers"][data["entries"][0]]
        val.write(Path(tmp) / "answers.json", json.dumps(data))
        must(command("--score", Path(tmp) / "answers.json")[0] == 1, "a lost answer exits 1")
        for extra in (("--sample", 1), ("--seed", 1), ("--out", page_file)):
            code, said = command("--score", Path(tmp) / "answers.json", *extra)
            must(code == 1 and "leave them out" in said, f"--score refuses {extra[0]}: {said}")
        one = data["entries"][0]
        for bad in ("", "[]", *(json.dumps({**data, **x}) for x in (
                {"entries": []}, {"entries": [one]}, {"entries": [one, one]}, {"ledgers": []},
                {"answers": []}, {"answers": {one: None}}, {"drawn_from": 9}, {"seed": 9})),
                    *(json.dumps({k: v for k, v in data.items() if k != key})
                      for key in ("sheet", "entries", "answers", "ledgers", "seed"))):
            val.write(Path(tmp) / "answers.json", bad)
            code, said = command("--score", Path(tmp) / "answers.json")
            must(code == 1 and "not a whole answers file" in said, f"a damaged file: {bad}, {said}")
        code, said = command("--score", Path(tmp) / "none.json")
        must(code == 1 and "none.json is missing" in said, f"no answers file: {said}")

    # Counting.
    data = {**blob, "answers": {i: {"answer": "right"} for i in ids}}
    data["answers"][ids[0]] = {"answer": "wrong", "note": "a comma"}
    data["answers"][ids[1]] = {"answer": "unsure", "note": "too faint"}
    lines, status = score(data, ledgers)
    must(status == 0 and "28 right, 1 wrong, 1 unsure, of 30" in lines, f"counts: {lines}")
    must("1 of the 29" in lines[-1] and "3% (95% range 1% to 17%" in lines[-1], lines[-1])
    must(any(x.startswith("wrong: 01-one, p. ") and x.endswith(": a comma") for x in lines),
         "a wrong reading is listed with its note")
    must(any(x.startswith("unsure: 01-one, p. ") and x.endswith(": too faint") for x in lines)
         and len(lines) == 4, f"an unsure one is listed too, and no right one: {lines}")
    lines, _ = score({**data, "drawn_from": 30}, ledgers)
    must(lines[-1].endswith("wrong, 3%"), f"a sample of every entry has no range: {lines[-1]}")
    del data["answers"][ids[2]]
    lines, status = score(data, ledgers)
    must(status == 1 and any(x.startswith("MISSING not answered") for x in lines),
         "an unanswered entry fails the count")
    must(not any("95% range" in x for x in lines), "no rate from a part-answered sheet")
    first = json.loads(json.dumps(ledgers))
    for e in first["01-one.json"]["settled"]:
        e["reading"] += "x"
    lines, status = score(data, first)
    must(status == 1 and any("no longer in the ledgers" in x for x in lines),
         "an answer for a changed entry fails the count")


def parser():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ledger", nargs="*", help="ledger files under thesis/ledger/")
    ap.add_argument("--all", action="store_true", help="every ledger under thesis/ledger/")
    ap.add_argument("--sample", type=int, metavar="N", help="draw N of the entries")
    ap.add_argument("--seed", type=int, help="which sample to draw, with --sample (default 1)")
    ap.add_argument("--out", help="the HTML file to write (default under review/)")
    ap.add_argument("--score", metavar="ANSWERS", help="count a saved answers file")
    ap.add_argument("--self-test", action="store_true")
    return ap


def out_file(args, names):
    """The page's file when --out does not give one."""
    stem = "all" if args.all else "+".join(Path(n).stem for n in names)
    if len(stem) > 120:  # guard: long-name (a file name holds 255 bytes at most)
        stem = f"{len(names)}-ledgers-{hashlib.sha256(stem.encode()).hexdigest()[:8]}"
    drawn = f"-sample{args.sample}-seed{args.seed}" if args.sample else ""
    return OUT / f"{stem}{drawn}.html"


def saved(path):
    """A saved answers file, whole: a cut or damaged one must not count as a clean sheet."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        whole = (data["sheet"] == sheet_id(data)
                 and all(isinstance(a, dict) for a in data["answers"].values()))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):  # guard: score-unreadable
        whole = False
    if not whole:  # guard: score-damaged
        raise SheetError(f"{path} is missing, or is not a whole answers file")
    return data


def run(args, tree, locate=located, cutter=pictures):
    """Write the page, or count a saved answers file: the exit code."""
    folder = tree.thesis / "ledger"
    try:
        if (args.score is not None) + args.all + bool(args.ledger) > 1:  # guard: one-source
            raise SheetError("give ledgers, --all or --score, only one of them")
        if args.score is not None and (args.sample, args.seed, args.out) != (None,) * 3:
            raise SheetError("--sample, --seed and --out make a page: leave them out of --score")
        if args.seed is not None and args.sample is None:  # guard: seed-alone
            raise SheetError("--seed picks a sample: give --sample too")
        args.seed = 1 if args.seed is None else args.seed
        if args.score is not None:
            data = saved(args.score)
            names = data["ledgers"]
        elif args.all:
            every = [p.name for p in sorted(folder.glob("*.json"))]
            names = [n for n in every if not n.endswith(LISTING)]
            for n in every:
                if n.endswith(LISTING):  # guard: listing-said
                    held = chosen({n: json.loads((folder / n).read_text(encoding="utf-8"))})
                    print(f"NOTE left out {n}: {len(held)} agent-settled entries")
        else:
            names = named(folder, args.ledger)
        if not names:  # guard: no-ledger
            raise SheetError("name a ledger, or use --all")
        if args.sample is not None and args.sample < 1:  # guard: sample
            raise SheetError("--sample takes a number above 0")
        for n in names:
            if not (folder / n).exists():
                raise SheetError(f"no ledger thesis/ledger/{n}")
        ledgers = {n: json.loads((folder / n).read_text(encoding="utf-8")) for n in names}
        if args.score is not None:
            lines, status = score(data, ledgers)
            print("\n".join(lines))
            return status
        entries = chosen(ledgers, args.sample, args.seed)
        if not entries:
            raise SheetError("no agent-settled entries in " + ", ".join(names))
        spots = {n: locate(tree, n) for n in {name: None for _, name, _ in entries}}
        seed = args.seed if args.sample else None
        page = build(entries, spots, cutter(tree), seed, len(chosen(ledgers)))
    except SheetError as err:
        print(f"ERROR {err}")
        return 1
    out = Path(args.out) if args.out else out_file(args, names)
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, encoding="utf-8", newline="\n")
    except OSError as err:  # guard: cannot-write
        print(f"ERROR cannot write {out}: {err}")
        return 1
    print(f"wrote {len(entries)} readings to {out}")
    return 0


def main(argv):
    args = parser().parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    self_check()
    if args.self_test:
        print("self-test passed")
        return 0
    return run(args, val.Tree(ROOT))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
