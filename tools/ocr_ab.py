"""
ocr_ab.py - the SE-2 comparison of prose OCR engines against hand-checked reference pages.

Three steps, each a subcommand:

    python tools/ocr_ab.py render OUTDIR     # page images for both engines (not committed)
    python tools/ocr_ab.py rapidocr OUTDIR   # Engine B: run RapidOCR on those images
    python tools/ocr_ab.py score             # count wrong characters per engine and page

Engine A (a vision model) is run by hand from the fixed prompt in
docs/design/thesis-digitization/ocr-ab/vision-prompt.md; its output is committed next to
Engine B's under docs/design/thesis-digitization/ocr-ab/<engine>/pNNN.md.

Counting rules, the same as docs/conversion-sample.md: characters are compared as the text
renders, and LaTeX counts as the glyphs it prints (an overbar or tilde is one character, a
subscript is its characters). Only some Markdown markup is dropped: heading and blockquote
markers, `**` and backslash escapes. Single `*` or `_` emphasis and list markers count as
characters; the prompt asks for neither, and no committed output uses them as markup (the only
`_` outside math are RapidOCR's own misreads, which are real errors). Whitespace never counts.
Punctuation, symbols, subscripts and accents all count. An end-of-line hyphen joined into its
word is the intended output.

`render` and `rapidocr` need PyMuPDF and RapidOCR; `score` needs only the standard library.
"""
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "source" / "Peter-Thesis.pdf"
DATA = ROOT / "docs" / "design" / "thesis-digitization" / "ocr-ab"

# Printed page -> 0-based PDF index. Read off each rendered page's printed number: the offset
# is +20 in Chapter I, +21 from p. 11 and +22 by p. 38, because unnumbered pages are bound in.
PAGES = {2: 22, 8: 28, 10: 30, 28: 49, 38: 60}

DPI = 300
STRIPS = 4          # overlapping horizontal strips per page, for the vision engine
OVERLAP = 150       # pixels shared by neighbouring strips
MIN_SCORE = 0.5     # RapidOCR boxes below this confidence are dropped as scan specks


# ----------------------------------------------------------------------------
# render: the page images both engines read
# ----------------------------------------------------------------------------
def render(outdir):
    import pymupdf
    from PIL import Image
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(PDF)
    for printed, index in PAGES.items():
        stem = f"p{printed:03d}"
        pix = doc[index].get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
        page = out / f"{stem}.png"
        pix.save(page)
        img = Image.open(page)
        img.resize((img.width // 2, img.height // 2)).save(out / f"{stem}-whole.png")
        step = img.height // STRIPS
        for i in range(STRIPS):
            top = max(0, i * step - OVERLAP)
            bottom = min(img.height, (i + 1) * step + OVERLAP)
            img.crop((0, top, img.width, bottom)).save(out / f"{stem}-strip{i + 1}.png")
        print(f"rendered printed p. {printed} from PDF index {index}")


# ----------------------------------------------------------------------------
# rapidocr: Engine B, plus the minimum post-processing any local pipeline would need
# ----------------------------------------------------------------------------
def _lines(result):
    """Group RapidOCR's word boxes into text lines, top to bottom, left to right."""
    boxes = []
    for box, text, score in zip(result.boxes, result.txts, result.scores):
        if score < MIN_SCORE or not text.strip():
            continue
        ys = [p[1] for p in box]
        boxes.append((sum(ys) / 4, max(ys) - min(ys), min(p[0] for p in box), text.strip()))
    if not boxes:
        return []
    boxes.sort()
    height = sorted(b[1] for b in boxes)[len(boxes) // 2]
    lines, current = [], [boxes[0]]
    for b in boxes[1:]:
        if b[0] - current[-1][0] > 0.5 * height:
            lines.append(current)
            current = [b]
        else:
            current.append(b)
    lines.append(current)
    return [(line[0][0], " ".join(b[3] for b in sorted(line, key=lambda b: b[2])))
            for line in lines]


def _postprocess(lines, page_height):
    """Drop the page number, then join a word broken by an end-of-line hyphen."""
    lines = [text for y, text in lines
             if not (y < 0.1 * page_height and re.fullmatch(r"[\d\s]+", text))]
    text = ""
    for i, line in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if line.endswith("-") and nxt[:1].islower():
            text += line[:-1]
        else:
            text += line + "\n"
    return text


def rapidocr(outdir):
    from PIL import Image
    from rapidocr import RapidOCR
    # The 180-degree text classifier is off: every page is upright, and with it on, whole
    # lines were read upside down as garbage (131 wrong characters on p. 2 instead of 4).
    engine = RapidOCR(params={"Global.use_cls": False, "Global.log_level": "error"})
    dest = DATA / "rapidocr"
    dest.mkdir(parents=True, exist_ok=True)
    timing = {}
    for printed in PAGES:
        stem = f"p{printed:03d}"
        page = Path(outdir) / f"{stem}.png"
        start = time.perf_counter()
        result = engine(str(page))
        timing[stem] = round(time.perf_counter() - start, 2)
        text = _postprocess(_lines(result), Image.open(page).height)
        (dest / f"{stem}.md").write_text(text, encoding="utf-8", newline="\n")
        print(f"{stem}: {timing[stem]} s")
    (dest / "timing.json").write_text(json.dumps(timing, indent=2) + "\n", encoding="utf-8",
                                      newline="\n")


# ----------------------------------------------------------------------------
# score: render both texts to glyphs, then count character edits
# ----------------------------------------------------------------------------
ACCENTS = {"bar": "̄", "overline": "̄", "tilde": "̃", "hat": "̂",
           "dot": "̇"}
SYMBOLS = {"vdots": "⋮", "ldots": "…", "cdots": "⋯", "cdot": "·",
           "times": "×", "{": "{", "}": "}", "%": "%", "$": "$", "&": "&"}
DROPPED = {"left", "right", "quad", "qquad", "begin", "end", "underline", "mathrm",
           "text", "displaystyle", ",", ";", "!"}


def _group(tex, i):
    """Return (content, next index) for the argument starting at tex[i]."""
    while i < len(tex) and tex[i] == " ":
        i += 1
    if i < len(tex) and tex[i] == "{":
        depth, j = 1, i + 1
        while j < len(tex) and depth:
            depth += {"{": 1, "}": -1}.get(tex[j], 0)
            j += 1
        return tex[i + 1:j - 1], j
    if i < len(tex) and tex[i] == "\\":
        m = re.match(r"\\([A-Za-z]+|.)", tex[i:])
        return m.group(0), i + len(m.group(0))
    return tex[i:i + 1], i + 1


def latex_glyphs(tex):
    """The characters a LaTeX fragment prints, in reading order."""
    out, i = [], 0
    while i < len(tex):
        c = tex[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", tex[i:])
            name = m.group(1)
            i += len(m.group(0))
            if name == "tag":
                arg, i = _group(tex, i)
                out.append("(" + latex_glyphs(arg) + ")")
            elif name in ACCENTS:
                arg, i = _group(tex, i)
                inner = latex_glyphs(arg)
                out.append(inner[:1] + ACCENTS[name] + inner[1:])
            elif name in ("begin", "end"):
                _, i = _group(tex, i)
            elif name == "\\":
                continue
            elif name in SYMBOLS:
                out.append(SYMBOLS[name])
            elif name not in DROPPED:
                out.append(name)
        elif c in "{}^_&":
            i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def glyphs(markdown):
    """Render Markdown with LaTeX to [(char, kind)], whitespace removed.

    kind is "word" (a letter or digit in prose), "punct" (any other prose character),
    "inline" (inside $...$) or "display" (inside $$...$$).
    """
    text = re.sub(r"(?m)^\s*#+\s*", "", markdown)          # heading markers are markup
    text = re.sub(r"(?m)^\s*>\s?", "", text)                # so are blockquote markers
    out = []
    for m in re.finditer(r"\$\$(.+?)\$\$|\$(.+?)\$|([^$]+)", text, re.S):
        display, inline, prose = m.groups()
        if display is not None:
            chunk, kind = latex_glyphs(display), "display"
        elif inline is not None:
            chunk, kind = latex_glyphs(inline), "inline"
        else:
            # Only bold markers and backslash escapes; see the module docstring for what counts.
            chunk, kind = prose.replace("**", "").replace("\\", ""), None
        # NFKC folds a printed-alike form onto its plain one (a Unicode subscript "₁" is the
        # glyph "_1" prints), then NFD splits an accent off its letter so it counts as one.
        chunk = unicodedata.normalize("NFKC", chunk).replace("−", "-")
        for ch in unicodedata.normalize("NFD", chunk):
            if ch.isspace():
                continue
            out.append((ch, kind or ("word" if ch.isalnum() else "punct")))
    return out


def align(ref, hyp):
    """Levenshtein alignment: a list of (op, ref_char, hyp_char, ref_index)."""
    n, m = len(ref), len(hyp)
    prev = list(range(m + 1))
    rows = [prev]
    for i in range(1, n + 1):
        cur = [i] + [0] * m
        r = ref[i - 1]
        for j in range(1, m + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != hyp[j - 1]))
        rows.append(cur)
        prev = cur
    ops, i, j = [], n, m
    while i or j:
        if i and j and rows[i][j] == rows[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            ops.append(("=" if ref[i - 1] == hyp[j - 1] else "sub", ref[i - 1], hyp[j - 1], i - 1))
            i, j = i - 1, j - 1
        elif i and rows[i][j] == rows[i - 1][j] + 1:
            ops.append(("del", ref[i - 1], "", i - 1))
            i -= 1
        else:
            ops.append(("ins", "", hyp[j - 1], max(i - 1, 0)))
            j -= 1
    return rows[n][m], ops[::-1]


def score_page(ref_md, hyp_md):
    ref = glyphs(ref_md)
    hyp = [c for c, _ in glyphs(hyp_md)]
    errors, ops = align([c for c, _ in ref], hyp)
    by_kind = {"word": 0, "punct": 0, "inline": 0, "display": 0}
    spans, span = [], None
    for op, r, h, idx in ops:
        if op == "=":
            if span:
                spans.append(span)
                span = None
            continue
        kind = ref[idx][1] if ref else "word"
        by_kind[kind] += 1
        if span is None:
            span = {"kind": kind, "at": idx, "ref": "", "hyp": ""}
        span["ref"] += r
        span["hyp"] += h
    if span:
        spans.append(span)
    for s in spans:                                       # a little context for the reader
        s["context"] = "".join(c for c, _ in ref[max(0, s["at"] - 12):s["at"] + 12])
    return {"chars": len(ref), "errors": errors, "by_kind": by_kind, "spans": spans}


def score(verbose=False):
    refs = sorted((DATA / "reference").glob("p*.md"))
    engines = sorted(d.name for d in DATA.iterdir()
                     if d.is_dir() and d.name != "reference" and any(d.glob("p*.md")))
    results = {}
    print("| Page | Characters | " + " | ".join(f"{e} errors (rate)" for e in engines) + " |")
    print("|---|---|" + "---|" * len(engines))
    totals = {e: 0 for e in engines}
    total_chars = 0
    for ref_path in refs:
        ref_md = ref_path.read_text(encoding="utf-8")
        row = {}
        for e in engines:
            hyp_path = DATA / e / ref_path.name
            if not hyp_path.exists():
                continue
            row[e] = score_page(ref_md, hyp_path.read_text(encoding="utf-8"))
            totals[e] += row[e]["errors"]
        chars = len(glyphs(ref_md))
        total_chars += chars
        results[ref_path.stem] = row
        cells = [f"{row[e]['errors']} ({row[e]['errors'] / chars:.2%})" if e in row else "-"
                 for e in engines]
        print(f"| p. {int(ref_path.stem[1:])} | {chars} | " + " | ".join(cells) + " |")
    print(f"| **All** | {total_chars} | "
          + " | ".join(f"**{totals[e]}** ({totals[e] / total_chars:.2%})" for e in engines) + " |")
    print()
    print("Errors by where they fall (word / punct / inline math / display math):")
    for e in engines:
        kinds = {k: sum(r[e]["by_kind"][k] for r in results.values() if e in r)
                 for k in ("word", "punct", "inline", "display")}
        print(f"  {e}: {kinds}")
    if verbose:
        for page, row in results.items():
            for e, res in row.items():
                for s in res["spans"]:
                    print(f"{page} {e} [{s['kind']}] ref={s['ref']!r} hyp={s['hyp']!r}"
                          f"  near {s['context']!r}")
    return results


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")              # overbars and the like, on Windows
    if len(argv) >= 2 and argv[0] in ("render", "rapidocr"):
        {"render": render, "rapidocr": rapidocr}[argv[0]](argv[1])
    elif argv[:1] == ["score"]:
        score(verbose="-v" in argv)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
