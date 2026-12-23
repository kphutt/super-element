"""
validate_equations.py - phase 3 of the validation system (SE-5): check a chapter's displayed
equations and inline formulas against a second, blind reading of the scan.

    python tools/validate_equations.py check FILE --section "Chapter II"   # exit 1 on any FAIL
    python tools/validate_equations.py check FILE --pages 11-33
    python tools/validate_equations.py crops FILE --section ... OUTDIR      # crops for the readers
    python tools/validate_equations.py merge RESULTS.json --model M --as second|judge
    python tools/validate_equations.py settle FILE --section ...           # judge -> ledger
    python tools/validate_equations.py fixtures                            # the acceptance test
    python tools/validate_equations.py --self-test                         # needs no scan

`--reference` in place of FILE and --section uses the fixture: the five hand-checked reference
pages plus the displayed equations of printed p. 20 (tests/equations/p020.md), with the files
in tests/equations/. The design is docs/design/thesis-digitization/validation.md, phase 3.

What is compared. Every displayed equation ($$...$$) and every inline formula ($...$)
is cut out of the 300 DPI page as a crop. Where it is on the page
comes from the committed RapidOCR reading (tools/validate_prose.py `read`), aligned with the
master the way the prose check aligns them. A fresh vision context reads each crop alone with
docs/design/thesis-digitization/equation-prompt.md, never seeing the master, and its LaTeX is
committed. Both LaTeX strings are reduced to the same token list by eq_tokens(): each printed
glyph with its script position (base, subscript, superscript, and nested scripts), accents
kept on their letter, layout commands dropped. The two token lists, and the two tag numbers,
must be equal. Unlike the prose glyph rule, $K_{22}$ and $K^{22}$ differ here.

Checks that read nothing, on the master alone:
  brace     every formula's braces balance, and no `$` is left unpaired
  row       no matrix row starts with a bare `[`, which LaTeX can take as the row break's
            optional length and not print; it is braced, `\\\\ {[K_{21}]}`
  tag       a new \\tag number is the next one: (2.16) after (2.15), (2.30a) after (2.29),
            (2.30b) after (2.30a); an appendix numbers its own by its letter, (A.1). A gap
            counts only where the file holds every page between the two equations. A tag in
            another chapter's numbering, or a tag seen before, is a restatement: it must print
            the same tokens as its first appearance, in this file or in the chapter file that
            defines it (`restated`), except a piece that a `kept` entry for that page and tag
            pins, one pin per occurrence; one no file defines fails
  reference every "Eq. (n)" or "Eqs. (a) and (b)" in the prose names a tag the master has,
            or a group of lettered tags (na), (nb) when no unlettered (n) exists
And one that reads the scan without a vision model:
  ocr-tag   RapidOCR's reading of each page has the same equation numbers at the right margin,
            in the same order, as the master's \\tag{}s on that page

A disagreement is one FAIL line. The ledger (one JSON file per chapter) settles it only where a
third blind reading, the judge, read the crop exactly as the master has it; `kept` entries pin
a printed oddity the master keeps on purpose (the last term of Eq. (2.17)), so a later "fix"
fails. `check`, `settle` and the self-test need only the standard library; `crops` needs PyMuPDF
and Pillow (tools/requirements-ocr-ab.txt, wheels only).
"""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("validate_prose", ROOT / "tools" / "validate_prose.py")
vp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vp)

DESIGN = ROOT / "docs" / "design" / "thesis-digitization"
PROMPT = DESIGN / "equation-prompt.md"
FIXTURES = ROOT / "tests" / "equations"
THESIS = ROOT / "thesis"
DPI = vp.DPI
PAD = {"display": (1.5, 0.6), "inline": (0.3, 0.45)}  # crop padding: char widths, line heights
CHAR_W = 30             # a pica typewriter at 300 DPI
ZOOM = {"display": 1, "inline": 2}
CONTEXT = 3             # tokens of context each side of a disagreement in a FAIL line
TAG_X = 0.65            # an equation number sits right of this share of the page width
FIXTURE_PAGES = ["2", "8", "10", "20", "28", "38"]


class Fail(dict):
    """One mismatch: page, type, and what each side shows."""


# ----------------------------------------------------------------------------
# eq_tokens: LaTeX to the glyphs it prints, each with its script position
# ----------------------------------------------------------------------------
ACCENTS = {"bar": "\u0304", "overline": "\u0304", "tilde": "\u0303", "widetilde": "\u0303",
           "hat": "\u0302", "widehat": "\u0302", "dot": "\u0307", "ddot": "\u0308",
           "underline": "\u0332", "vec": "\u20d7"}
SYMBOLS = {"vdots": "⋮", "ldots": "…", "dots": "…", "cdots": "⋯", "cdot": "·", "times": "×",
           "pm": "±", "mp": "∓", "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "ne": "≠",
           "neq": "≠", "approx": "≈", "int": "∫", "sum": "Σ", "partial": "∂", "infty": "∞",
           "prime": "′", "lbrace": "{", "rbrace": "}", "langle": "⟨", "rangle": "⟩",
           "{": "{", "}": "}", "%": "%", "$": "$", "&": "&", "_": "_", "|": "‖",
           "lbrack": "[", "rbrack": "]", "to": "→", "rightarrow": "→", "equiv": "≡"}
GREEK = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε",
         "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "θ",
         "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ",
         "sigma": "σ", "tau": "τ", "phi": "φ", "varphi": "φ", "chi": "χ", "psi": "ψ",
         "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ",
         "Pi": "Π", "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω"}
DROPPED = {"left", "right", "big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl", "Bigr",
           "quad", "qquad", "displaystyle", "textstyle", "limits", "nolimits", ",", ";", "!",
           ":", " ", "nonumber", "notag", "hfill"}
CONTENT = {"mathrm", "text", "textrm", "mathit", "mathbf", "mathsf", "operatorname", "mbox",
           "textit", "textbf", "boldsymbol"}
OPEN = {"bmatrix": ("[", "]"), "pmatrix": ("(", ")"), "Bmatrix": ("{", "}"),
        "vmatrix": ("|", "|"), "Vmatrix": ("‖", "‖"), "cases": ("{", "")}


def _glyph(text):
    """A printed glyph: NFKC, the minus sign folded, accents split off and kept in order."""
    text = unicodedata.normalize("NFKC", text).replace("−", "-").replace("'", "′")
    return unicodedata.normalize("NFD", text)


# The optional length of a row break, `\\[4pt]`.
ROW_LENGTH = re.compile(r"\s*\[\s*[+-]?(?:\d+\.?\d*|\.\d+)\s*"
                        r"(?:pt|em|ex|mu|mm|cm|in|pc|bp)\s*\]")


class _Parser:
    def __init__(self, tex):
        self.t, self.i, self.tags = tex, 0, []

    def _space(self):
        while self.i < len(self.t) and self.t[self.i] in " \t\r\n~":
            self.i += 1

    def seq(self, path, closing=False):
        out = []
        while True:
            self._space()
            if self.i >= len(self.t):
                return out
            if self.t[self.i] == "}":
                self.i += 1
                if closing:
                    return out
                continue
            if self.t[self.i] in "_^":
                base = []  # a script with no base: attach it to nothing
            else:
                base = self.atom(path)
            subs, sups = [], []
            while True:
                self._space()
                if self.i < len(self.t) and self.t[self.i] in "_^":
                    c = self.t[self.i]
                    self.i += 1
                    (subs if c == "_" else sups).extend(self.operand(path + c))
                elif self.i < len(self.t) and self.t[self.i] == "'":
                    self.i += 1
                    sups.append((path + "^", "′"))
                else:
                    break
            # A subscript and a superscript on one base print stacked: order them one way.
            out += base + subs + sups

    def operand(self, path):
        self._space()
        if self.i >= len(self.t):
            return []
        if self.t[self.i] == "{":
            self.i += 1
            return self.seq(path, closing=True)
        if self.t[self.i] == "\\":
            return self.command(path)
        return self.atom(path)

    def group_text(self):
        self._space()
        if self.i < len(self.t) and self.t[self.i] == "{":
            depth, j = 1, self.i + 1
            while j < len(self.t) and depth:
                depth += {"{": 1, "}": -1}.get(self.t[j], 0)
                j += 1
            out, self.i = self.t[self.i + 1:j - 1], j
            return out
        out = self.t[self.i:self.i + 1]
        self.i += 1
        return out

    def atom(self, path):
        c = self.t[self.i]
        if c == "{":
            self.i += 1
            return self.seq(path, closing=True)
        if c == "\\":
            return self.command(path)
        self.i += 1
        if c == "&":
            return []
        if c == "'":
            return [(path + "^", "′")]
        g = _glyph(c)
        return [] if not g.strip() else [(path, g)]

    def command(self, path):
        m = re.match(r"\\([A-Za-z]+\*?|.)", self.t[self.i:])
        self.i += len(m.group(0))
        name = m.group(1)
        if name == "\\":
            # Only a length, `\\[4pt]`, is layout: a reading's `\\ [K_{21}]` is a printed entry.
            m = ROW_LENGTH.match(self.t, self.i)  # guard: row-entry
            self.i = m.end() if m else self.i
            return []
        if name in ("tag", "tag*"):
            self.tags.append("(" + render(eq_tokens(self.group_text())[0]) + ")")
            return []
        if name in ACCENTS:
            arg = self.operand(path)
            return [(p, unicodedata.normalize("NFD", g + ACCENTS[name])) if p == path else (p, g)
                    for p, g in arg]
        if name in ("frac", "dfrac", "tfrac"):
            a, b = self.operand(path), self.operand(path)
            return [(path, "\\frac{")] + a + [(path, "}{")] + b + [(path, "}")]
        if name == "sqrt":
            self._space()
            opening = "√("
            if self.t[self.i:self.i + 1] == "[":  # the 3 of a cube root
                end = self.t.index("]", self.i)
                # Inside the root's own mark: as a superscript it would equal x^{3}\sqrt{T}.
                opening = "√[" + render(eq_tokens(self.t[self.i + 1:end])[0]) + "]("
                self.i = end + 1
            return [(path, opening)] + self.operand(path) + [(path, ")")]
        if name in ("begin", "end"):
            env = self.group_text().rstrip("*")
            if name == "begin" and env == "array":
                self.group_text()
            pair = OPEN.get(env)
            if not pair or not pair[name == "end"]:
                return []
            return [(path, pair[name == "end"])]
        if name in CONTENT:
            return self.operand(path)
        if name in ("left", "right"):
            self._space()
            if self.t[self.i:self.i + 1] == ".":
                self.i += 1
            return []
        if name in DROPPED:
            return []
        if name in SYMBOLS:
            return [(path, SYMBOLS[name])]
        if name in GREEK:
            return [(path, GREEK[name])]
        return [(path, "\\" + name)]


def eq_tokens(tex):
    """(tokens, tags) for a LaTeX fragment. A token is (script path, glyph): the path is ""
    on the baseline, "_" in a subscript, "^" in a superscript, "^_" in a superscript's
    subscript, and so on. The glyph keeps its accents as combining marks."""
    p = _Parser(tex)
    return p.seq(""), p.tags


def render(tokens):
    """Tokens back to compact LaTeX, for a FAIL line: $K_{22}$ renders "K_{22}"."""
    out, k = [], 0
    while k < len(tokens):
        path = tokens[k][0]
        run = []
        while k < len(tokens) and tokens[k][0] == path:
            run.append(tokens[k][1])
            k += 1
        text = "".join(unicodedata.normalize("NFC", g) for g in run)
        for c in reversed(path):
            text = f"{c}{{{text}}}"
        out.append(text)
    return "".join(out)


def row_opens_on_bracket(tex):
    r"""True if a row break is followed by a bare `[`. LaTeX can read `\\ [K_{21}]` as the
    break's optional length and print nothing for it, so a master braces it: `\\ {[K_{21}]}`.
    A real length, `\\[4pt]`, is layout and passes."""
    return re.search(r"(?<!\\)(?:\\\\)+(?!" + ROW_LENGTH.pattern + r")\s*\[", tex) is not None


def braces_balance(tex):
    depth = 0
    for m in re.finditer(r"\\.|[{}]", tex):
        if m.group(0) == "{":
            depth += 1
        elif m.group(0) == "}":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


# ----------------------------------------------------------------------------
# Formulas in the master, and where each is on the page
# ----------------------------------------------------------------------------
FORMULA = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$", re.S)
NUMBER = r"(?:[0-9]+|[A-Z])[.,][0-9]+[a-z]?"  # 2.16, 2.30a, or A.1 in Appendix A
REF = re.compile(r"\bEqs?\.\s*((?:\(\s*" + NUMBER + r"\s*\)(?:\s*(?:,|and|to|-|–|or)\s*)*)+)")
REF_TAG = re.compile(r"\(\s*(" + NUMBER + r")\s*\)")
REF_WORD = re.compile(r"(?i)eqs?\.?|and|or|to|through|-|,")
TAG_WORD = re.compile(r"\(?(" + NUMBER + r")\)?[.,;:]*")


def formulas(page_text):
    """[(kind, tex, start, end)] on one page: every display formula and every inline one.
    HTML comments are blanked first. An inline formula is listed whatever it holds: a rule such
    as "only one with an accent" would drop $[\\bar{K}]$ from the list with its bar."""
    blank = vp.COMMENT.sub(lambda m: " " * len(m.group(0)), page_text)
    out = []
    for m in FORMULA.finditer(blank):
        if m.group(1) is not None:
            out.append(("display", m.group(1), m.start(), m.end()))
        else:
            out.append(("inline", m.group(2), m.start(), m.end()))
    return out


def prose_of(page_text):
    """The page with every formula and comment blanked: where cross-references are found."""
    blank = vp.COMMENT.sub(lambda m: " " * len(m.group(0)), page_text)
    return FORMULA.sub(lambda m: " " * len(m.group(0)), blank)


def locate(page_text, reading):
    """{formula start: [x0, y0, x1, y1]} for each formula, from the RapidOCR alignment.

    A displayed equation is the union of the reading lines that align mostly with it, the
    line where RapidOCR read its equation number, and the script lines absorb_scripts() then
    gives them (each to the nearest equation line). The number anchors the equation, so a
    small change to the master, such as a dropped minus, cannot tip a line that is half
    misread out of the equation. An inline formula is the union of the reading words its
    glyphs align with.
    """
    mg, rg, ops, _ = vp.page_alignment(page_text, 0, reading, GREEK)  # guard: greek
    forms = formulas(page_text)
    owner = {}
    for n, (kind, tex, a, b) in enumerate(forms):
        for gi, g in enumerate(mg):
            if a <= g[2] < b:
                owner[gi] = n
    votes, words, seen = {}, {}, {}
    for op, i, j in ops:
        if j is None:
            continue
        tot, disp = seen.get(rg[j][1], (0, 0))
        seen[rg[j][1]] = (tot + 1, disp + (i is not None and mg[i][1] == "display"))
        if i is None or i not in owner:
            continue
        n = owner[i]
        if forms[n][0] == "display":
            votes.setdefault(rg[j][1], {}).setdefault(n, 0)
            votes[rg[j][1]][n] += 1
        else:
            words.setdefault(n, set()).add(rg[j][2])
    display_line = {li for li, (tot, disp) in seen.items() if disp * 2 > tot}
    anchors = {}
    for _y, tag, li in ocr_tags(reading, lines=True):
        anchors.setdefault(tag.replace(",", "."), []).append(li)
    for n, (kind, tex, a, b) in enumerate(forms):
        tags = eq_tokens(tex)[1] if kind == "display" else []
        for li in anchors.get(tags[0] if tags else None, []):  # guard: anchor
            display_line.add(li)
            votes[li] = {n: len(mg) + 1}
    vp.absorb_scripts(reading, rg, display_line)
    line_box = {li: [min(s["box"][0] for s in line), min(s["box"][1] for s in line),
                     max(s["box"][2] for s in line), max(s["box"][3] for s in line)]
                for li, line in enumerate(reading["lines"])}
    lines_of = {}
    for li in display_line:
        if li in votes:
            n = max(votes[li], key=lambda k: (votes[li][k], -k))
            lines_of.setdefault(n, []).append(li)
    for li in display_line:
        if li in votes:
            continue
        mid = (line_box[li][1] + line_box[li][3]) / 2
        near = [(abs((line_box[o][1] + line_box[o][3]) / 2 - mid), n)
                for n, ls in lines_of.items() for o in ls]
        if near:
            lines_of[min(near)[1]].append(li)
    out = {}
    for n, (kind, tex, a, b) in enumerate(forms):
        if kind == "display" and n in lines_of:
            bs = [line_box[li] for li in lines_of[n]]
        elif kind == "inline" and n in words:
            bs = []
            for li, wi in sorted(words[n]):
                flat = [w for seg in reading["lines"][li] for w in seg["words"]]
                bs.append(flat[wi][1])
        else:
            continue
        out[a] = [min(x[0] for x in bs), min(x[1] for x in bs), max(x[2] for x in bs),
                  max(x[3] for x in bs)]
    return out


def line_height(reading):
    hs = sorted(s["box"][3] - s["box"][1] for line in reading["lines"] for s in line)
    return hs[len(hs) // 2] if hs else 60


def crop_box(reading, kind, box):
    lh = line_height(reading)
    w, h = reading["size"]
    px, py = int(PAD[kind][0] * CHAR_W), int(PAD[kind][1] * lh)
    return [max(0, box[0] - px), max(0, box[1] - py), min(w, box[2] + px), min(h, box[3] + py)]


def crop_id(reading, kind, box):
    key = json.dumps([reading["pdf_index"], DPI, ZOOM[kind], PAD[kind], kind,
                      crop_box(reading, kind, box)])
    return hashlib.sha256(key.encode()).hexdigest()[:16]


# ----------------------------------------------------------------------------
# The check
# ----------------------------------------------------------------------------
def roman(s):
    return vp.page_order(s.lower())[1]


def chapter_of(label, sections):
    """What a page's equation numbers start with: the chapter's number, an appendix's letter
    ((A.1) in Appendix A), or None elsewhere."""
    m = re.fullmatch(r"Chapter ([IVX]+)|Appendix ([A-Z])", sections.get(label, ""))
    return (m.group(2) or roman(m.group(1))) if m else None


def parse_tag(tag):
    m = re.fullmatch(r"\(([0-9]+|[A-Z])[.]([0-9]+)([a-z]?)\)", tag)
    if not m:
        return None
    ch = m.group(1)
    return (int(ch) if ch.isdigit() else ch, int(m.group(2)), m.group(3))


def successors(t):
    ch, n, letter = t
    out = {(ch, n + 1, ""), (ch, n + 1, "a")}
    if letter:
        out.add((ch, n, chr(ord(letter) + 1)))
    return out


def load_json(path, empty):
    if path is None or not path.exists():
        return empty
    return json.loads(path.read_text(encoding="utf-8"))


LEDGER_SETTLED = {"page", "kind", "tag", "master", "reading", "scan", "by", "evidence", "reason"}
LEDGER_KEPT = {"page", "tag", "master", "reason"}


def ledger_fails(ledger):
    fails = []
    for n, e in enumerate(ledger.get("settled", [])):
        if set(e) != LEDGER_SETTLED or e.get("scan") != "master":  # guard: ledger-invalid
            fails.append(Fail(page=e.get("page", "-"), type="ledger",
                              detail=f"settled entry {n} is malformed or does not side with the "
                                     "master (fix the master instead)"))
        elif not isinstance(e["by"], str) or e["by"] not in vp.SETTLERS:  # guard: ledger-by
            fails.append(Fail(page=e["page"], type="ledger",
                              detail=f"settled entry {n} is by {e['by']!r}, not one of "
                                     f"{', '.join(sorted(vp.SETTLERS))}"))
    for n, e in enumerate(ledger.get("kept", [])):
        if set(e) != LEDGER_KEPT or not eq_tokens(e.get("master", ""))[0]:  # guard: kept-invalid
            fails.append(Fail(page=e.get("page", "-"), type="ledger",
                              detail=f"kept entry {n} is malformed"))
    if set(ledger) - {"about", "settled", "kept"}:
        fails.append(Fail(page="-", type="ledger", detail="unknown top-level keys"))
    return fails


def _contains(hay, needle):
    return any(hay[k:k + len(needle)] == needle for k in range(len(hay) - len(needle) + 1))


def _prints(hay, piece):
    """A run of the tokens renders as the piece, even one cut inside a fraction."""
    return any(render(hay[k:n]) == piece
               for k in range(len(hay)) for n in range(k + 1, len(hay) + 1))


def diff_windows(master, reading):
    """[(master piece, reading piece)] for each run where two token lists differ, with
    CONTEXT tokens each side; runs whose context touches are merged."""
    ops = [op for op in SequenceMatcher(None, master, reading, autojunk=False).get_opcodes()
           if op[0] != "equal"]
    spans = []
    for tag, a1, a2, b1, b2 in ops:
        lo_a, hi_a = max(0, a1 - CONTEXT), min(len(master), a2 + CONTEXT)
        lo_b, hi_b = max(0, b1 - CONTEXT), min(len(reading), b2 + CONTEXT)
        if spans and lo_a <= spans[-1][1]:
            spans[-1][1], spans[-1][3] = hi_a, hi_b
        else:
            spans.append([lo_a, hi_a, lo_b, hi_b])
    return [(render(master[a:b]), render(reading[c:d])) for a, b, c, d in spans]


def check_text(text, expected, ocr, second, judge, ledger, sections, tag_index=None,
               other_pages=()):
    """Check one master text. Returns {fails, items, notes, pages}.

    ocr: {page: RapidOCR reading}; second, judge: {"readings": {crop id: {"latex": ...}}};
    sections: {page: section name}; tag_index: equations other chapter files define,
    {tag: (file, page, tokens)}; other_pages: pages that other files sharing this ledger hold.
    """
    fails, notes, items = [], [], []
    pins_left = {}  # (page, tag): the `kept` pins not yet used, shared by every restatement
    pages, f = vp.parse_pages(text)
    fails += [Fail(page=x["page"], type=x["type"], detail=x["detail"]) for x in f]
    for label in expected:
        if label not in pages:  # guard: page-missing
            fails.append(Fail(page=label, type="page",
                              detail="the section has this page; the file has no marker for it"))
    fails += ledger_fails(ledger)
    ledger = {"settled": [e for e in ledger.get("settled", []) if set(e) == LEDGER_SETTLED],
              "kept": [e for e in ledger.get("kept", []) if set(e) == LEDGER_KEPT]}
    pins = {(e["page"], e["kind"], e["tag"], e["master"], e["reading"]): e
            for e in ledger["settled"]}
    used = set()
    first_seen = {}    # tag -> (page, tokens)
    last_new = {}      # chapter -> (tag tuple, page)
    order = list(pages)
    for label, (a, b) in pages.items():
        body = text[a:b]
        forms = formulas(body)
        blank = vp.COMMENT.sub(lambda m: " " * len(m.group(0)), body)
        if "$" in FORMULA.sub("", blank):  # guard: dollar
            fails.append(Fail(page=label, type="brace", detail="a `$` is never closed"))
        chap = chapter_of(label, sections)
        reading = ocr.get(label)
        if forms and reading is None:  # guard: no-ocr
            fails.append(Fail(page=label, type="reading",
                              detail="formulas on this page but no RapidOCR reading to find them"))
        where = locate(body, reading) if (forms and reading) else {}
        page_tags = []
        for kind, tex, s, e in forms:
            toks, tags = eq_tokens(tex)
            name = (tags[0] if tags else "untagged") if kind == "display" else f"${tex}$"
            if not braces_balance(tex):  # guard: brace
                fails.append(Fail(page=label, type="brace", where=name,
                                  detail=f"unbalanced braces in {name}"))
            if row_opens_on_bracket(tex):  # guard: row
                fails.append(Fail(page=label, type="row", where=name,
                                  detail=f"a matrix row in {name} starts with a bare `[`, which "
                                         "LaTeX can take as a length and not print; brace it, "
                                         "`\\\\ {[...]}`"))
            if kind == "display" and tags:
                page_tags.append(tags[0])
                t = parse_tag(tags[0])
                if t is None:  # guard: tag-form
                    fails.append(Fail(page=label, type="tag", where=name,
                                      detail=f"{tags[0]} is not an equation number"))
                elif tags[0] in first_seen or t[0] != chap:
                    # A restatement: its first appearance is earlier in this file, or in
                    # another chapter file (the thesis-wide index).
                    if tags[0] in first_seen:
                        p0, t0 = first_seen[tags[0]]
                        where0 = f"p. {p0}"
                    elif tags[0] in (tag_index or {}):  # guard: restated-index
                        f0, p0, t0 = tag_index[tags[0]]
                        where0 = f"{f0} p. {p0}"
                    else:
                        t0 = None
                    if t0 is None:  # guard: restated-unknown
                        fails.append(Fail(page=label, type="tag", where=name,
                                          detail=f"{tags[0]} is not in this chapter's numbering "
                                                 "and is not a restatement of one the thesis "
                                                 "has"))
                    elif t0 != toks:
                        # A restatement printed unlike its first appearance fails, unless a
                        # `kept` entry for this page and tag pins exactly that piece as printed.
                        # Each pin excuses one window on its page and tag, so two identical
                        # differences need two pins, in one restatement or across several.
                        # A piece cut inside a fraction, `}n^{2}`, is no LaTeX of its own, so
                        # its pin matches as written.
                        kept_here = pins_left.setdefault((label, tags[0]), [  # guard: restated-kept-twice
                            render(eq_tokens(e["master"])[0]) if braces_balance(e["master"])
                            else e["master"] for e in ledger["kept"]  # guard: kept-whole
                            if e["page"] == label and e["tag"] == tags[0]])
                        for here, there in diff_windows(toks, t0):
                            if here in kept_here:  # guard: restated-kept
                                kept_here.remove(here)  # guard: restated-kept-once
                                continue
                            fails.append(Fail(  # guard: restated
                                page=label, type="restated", where=name, master=here,
                                reading=there, vs=f"its first appearance on {where0}"))
                else:
                    prev = last_new.get(chap)
                    if prev and t <= prev[0]:  # guard: tag-order
                        fails.append(Fail(page=label, type="tag", where=name,
                                          detail=f"{tags[0]} does not rise after "
                                                 f"{prev[0][0]}.{prev[0][1]}{prev[0][2]}"))
                    elif prev and _all_held(prev[1], label, order, sections) \
                            and t not in successors(prev[0]):  # guard: tag-gap
                        fails.append(Fail(page=label, type="tag", where=name,
                                          detail=f"{tags[0]} skips numbers after "
                                                 f"({prev[0][0]}.{prev[0][1]}{prev[0][2]})"))
                    elif not prev and _chapter_held(label, order, sections) \
                            and t not in {(chap, 1, ""), (chap, 1, "a")}:  # guard: tag-first
                        fails.append(Fail(page=label, type="tag", where=name,
                                          detail=f"the chapter's first equation is {tags[0]}"))
                    last_new[chap] = (t, label)
                    first_seen[tags[0]] = (label, toks)
            if s not in where:
                if reading is not None:  # guard: locate
                    fails.append(Fail(page=label, type="locate", where=name,
                                      detail=f"{name} could not be found in the page's reading"))
                continue
            cid = crop_id(reading, kind, where[s])
            item = {"page": label, "kind": kind, "name": name, "tex": tex, "tokens": toks,
                    "tags": tags, "crop": cid, "box": crop_box(reading, kind, where[s]),
                    "pdf_index": reading["pdf_index"]}
            items.append(item)
            got = second.get("readings", {}).get(cid)
            if got is None:  # guard: no-second
                fails.append(Fail(page=label, type="reading", where=name,
                                  detail=f"no second reading of crop {cid}"))
                continue
            rtoks, rtags = reading_tokens(got["latex"], kind)
            item["reading"], item["rtokens"] = got["latex"], rtoks
            ok = rtoks == toks and (kind == "inline" or rtags == tags)  # guard: compare
            if ok:
                continue
            pin = (label, kind, name, render(toks) + "".join(tags), render(rtoks) + "".join(rtags))
            if pin in pins:  # guard: settled
                used.add(pin)
                item["settled"] = pins[pin]
                why = vp.unread(pins[pin], cid, judge)
                if why:
                    fails.append(Fail(page=label, type="ledger", where=name,
                                      detail=f"{name}: {why}"))
                continue
            item["open"] = True
            wins = diff_windows(toks, rtoks)
            if kind == "display" and rtags != tags:
                wins.append(("".join(tags) or "no number", "".join(rtags) or "no number"))
            for m_piece, r_piece in wins:
                fails.append(Fail(page=label, type=kind, where=name, master=m_piece,
                                  reading=r_piece, item=item))
        # Kept oddities must still be there.
        for e in ledger.get("kept", []):
            if e["page"] != label:
                continue
            want = eq_tokens(e["master"])[0]
            hit = [toks for kind, tex, s, _ in forms for toks, tags in [eq_tokens(tex)]
                   if not e["tag"] or e["tag"] in tags]
            whole = braces_balance(e["master"])  # a cut piece must print as written
            if not any(_contains(h, want) if whole else _prints(h, e["master"])
                       for h in hit):  # guard: kept
                fails.append(Fail(page=label, type="kept", where=e["tag"] or "-",
                                  detail=f"the master no longer prints {e['master']!r} "
                                         f"({e['reason']})"))
        # RapidOCR's equation numbers at the right margin.
        if reading is not None and (page_tags or forms):
            got_tags = ocr_tags(reading)
            if [t.replace(",", ".") for t in got_tags] != page_tags:  # guard: ocr-tag
                pin = (label, "ocr-tag", "-", " ".join(page_tags), " ".join(got_tags))
                if pin in pins:
                    used.add(pin)
                else:
                    fails.append(Fail(page=label, type="ocr-tag", where="-",
                                      master=" ".join(page_tags) or "none",
                                      reading=" ".join(got_tags) or "none"))
    # Cross-references.
    defined = set(first_seen) | set(tag_index or {})
    for label, (a, b) in pages.items():
        for m in REF.finditer(prose_of(text[a:b])):
            for r in REF_TAG.finditer(m.group(1)):
                tag = "(" + r.group(1) + ")"
                # "Eq. (2.10)" may name the group (2.10a), (2.10b) as a whole.
                group = any(  # guard: reference-group
                    d[:-2] == tag[:-1] and d[-2].isalpha() for d in defined)
                if tag not in defined and not group:  # guard: reference
                    fails.append(Fail(page=label, type="reference", where=tag,
                                      detail=f"{m.group(0).strip()!r} names {tag}, which no "
                                             "equation has"))
    # Ledger entries on pages this file does not hold. A ledger shared by several files (the
    # fixture's) names the other files' pages in other_pages, and those files check them; an
    # entry on a page no checked file holds (p. 83 typed for p. 38) settles or keeps nothing,
    # so it fails rather than sitting unseen.
    for e in ledger["settled"] + ledger["kept"]:
        if e["page"] not in pages and e["page"] not in other_pages:  # guard: ledger-page
            fails.append(Fail(page=e["page"], type="ledger",
                              detail=f"ledger entry for {e['tag'] or '-'} is on p. {e['page']}, "
                                     "a page no checked file holds"))
    for e in ledger["settled"]:
        if e["page"] in pages and (e["page"], e["kind"], e["tag"], e["master"],
                                   e["reading"]) not in used:
            notes.append(f"stale ledger entry p. {e['page']} {e['tag']}: matches no disagreement")
    return {"fails": fails, "items": items, "notes": notes, "pages": pages}


def reading_tokens(latex, kind):
    """A second reading's tokens. An inline crop may catch punctuation either side of the
    formula; that is the prose check's to compare, so it is trimmed here."""
    tex = latex.strip()
    if tex.startswith("$$") and tex.endswith("$$"):
        tex = tex[2:-2]
    elif tex.startswith("$") and tex.endswith("$"):
        tex = tex[1:-1]
    toks, tags = eq_tokens(tex.replace("$", ""))
    if kind == "inline":
        while toks and toks[-1][0] == "" and toks[-1][1] in ".,;:":
            toks = toks[:-1]
        while toks and toks[0][0] == "" and toks[0][1] in ".,;:":
            toks = toks[1:]
    return toks, tags


def ocr_tags(reading, lines=False):
    """Equation numbers RapidOCR read at the right margin, top to bottom; with lines=True,
    [(y, number, reading line)].

    A number in prose ends a line too ("... neglected in Eq. (2.15)."), so a word right after
    a reference word ("Eq.", "Eqs.", "and", "or", "to") is a cross-reference, not a number.
    """
    width = reading["size"][0]
    out = []
    for li, line in enumerate(reading["lines"]):
        flat = [w for seg in line for w in seg["words"]]
        for k, (text, box) in enumerate(flat):
            m = TAG_WORD.fullmatch(text)
            prev = flat[k - 1][0] if k else ""
            if m and box[0] > TAG_X * width and ("(" in text or ")" in text) \
                    and not REF_WORD.fullmatch(prev):  # guard: ocr-ref
                out.append((box[1], "(" + m.group(1) + ")", li))
    out.sort()
    return out if lines else [t for _, t, _ in out]


def _all_held(p0, p1, order, sections):
    """Does the file hold every printed page from p0 to p1 of their section?"""
    seq = [p for p, s in sections.items() if s == sections.get(p1)]
    seq.sort(key=vp.page_order)
    if p0 not in seq or p1 not in seq:
        return False
    need = seq[seq.index(p0):seq.index(p1) + 1]
    return all(p in order for p in need)


def _chapter_held(p1, order, sections):
    seq = sorted((p for p, s in sections.items() if s == sections.get(p1)), key=vp.page_order)
    return bool(seq) and _all_held(seq[0], p1, order, sections)


def format_fail(label, f):
    where = f" {f['where']}" if f.get("where") not in (None, "-") else ""
    if "master" in f:
        vs = f.get("vs") or ("RapidOCR" if f["type"] == "ocr-tag" else "second reading")
        return (f"FAIL {label} p. {f['page']} [{f['type']}{where}] master \"{f['master']}\" "
                f"vs {vs} \"{f['reading']}\"")
    return f"FAIL {label} p. {f['page']} [{f['type']}{where}] {f['detail']}"


def report(label, result, verbose=False):
    for f in result["fails"]:
        print(format_fail(label, f))
    for n in result["notes"]:
        print(f"NOTE {n}")
    if verbose:
        for it in result["items"]:
            state = "settled" if "settled" in it else ("open" if it.get("open") else "agrees")
            print(f"ok   {label} p. {it['page']} [{it['kind']} {it['name']}] crop {it['crop']}: "
                  f"{state}")
    print(f"{label}: {len(result['pages'])} pages, {len(result['items'])} formulas read, "
          f"{len(result['fails'])} FAIL")
    return 1 if result["fails"] else 0  # guard: exit


# ----------------------------------------------------------------------------
# Inputs
# ----------------------------------------------------------------------------
def sections_map():
    return {p["printed"]: p["section"] for p in vp.page_map()["pages"] if p["printed"]}


def fixture_master():
    """The five reference pages and the p. 20 equations, in page order, each after its marker."""
    out = []
    for p in FIXTURE_PAGES:
        src = FIXTURES / "p020.md" if p == "20" else vp.REFERENCE / f"{vp.stem(p)}.md"
        out.append(f"<!-- page {p} -->\n\n" + src.read_text(encoding="utf-8").rstrip("\n")
                   + "\n\n")
    return "".join(out)


def fixture_ocr():
    out = vp.load_readings(vp.FIXTURES / "rapidocr", FIXTURE_PAGES)
    out.update(vp.load_readings(FIXTURES / "rapidocr", FIXTURE_PAGES))
    return out


def tags_in_text(text, name, sections):
    """{tag: (file name, page, tokens)} for each equation a chapter text defines: a number in
    its own chapter's numbering, at its first appearance. A restatement defines nothing."""
    out = {}
    pages, _ = vp.parse_pages(text)
    for label, (a, b) in pages.items():
        for kind, tex, *_ in formulas(text[a:b]):
            toks, tags = eq_tokens(tex)
            for t in tags:
                parsed = parse_tag(t)
                if kind == "display" and parsed and parsed[0] == chapter_of(label, sections):
                    out.setdefault(t, (name, label, toks))
    return out


def tags_in_thesis(exclude, sections):
    """The thesis-wide index: tags_in_text() over every chapter file but the one checked."""
    out = {}
    for path in sorted(THESIS.glob("*.md")):
        if path.resolve() != exclude:
            for t, v in tags_in_text(path.read_text(encoding="utf-8"), path.name,
                                     sections).items():
                out.setdefault(t, v)
    return out


# The fixture is two chapter files, so a restatement crosses files as it does in the thesis:
# p. 38 (Chapter III) restates Eqs. (2.16) and (2.17), defined on p. 20 (Chapter II).
FIXTURE_FILES = [("fixture chapters I-II", ["2", "8", "10", "20", "28"]),
                 ("fixture chapter III", ["38"])]


def split_fixture(text):
    """[(file name, pages, file text)]: the combined fixture text cut at its page markers."""
    marks = list(vp.MARKER.finditer(text))
    chunk = {m.group(1): text[m.start():(marks[k + 1].start() if k + 1 < len(marks)
                                         else len(text))] for k, m in enumerate(marks)}
    return [(name, pages, "".join(chunk.get(p, "") for p in pages))
            for name, pages in FIXTURE_FILES]


def check_fixture(text, ocr, second, judge, ledger, sections):
    """check_text on each fixture file, each with the other files as its thesis-wide index."""
    files = split_fixture(text)
    out = {"fails": [], "items": [], "notes": [], "pages": {}}
    for name, pages, sub in files:
        index = {}
        for other, _, osub in files:
            if other != name:
                index.update(tags_in_text(osub, other, sections))
        others = {p for other, opages, _ in files if other != name for p in opages}
        res = check_text(sub, pages, ocr, second, judge, ledger, sections, index, others)
        out["fails"] += res["fails"]
        out["items"] += res["items"]
        out["pages"].update(res["pages"])
        out["notes"] += res["notes"]
    return out


def shown(path):
    """A path as printed: relative to the repo inside it, as given outside it."""
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def resolve(args):
    """(label, text, expected, ocr, second path, judge path, ledger path, tag index)."""
    if args.reference:
        return ("fixture pages", fixture_master(), FIXTURE_PAGES, fixture_ocr(),
                FIXTURES / "readings.json", FIXTURES / "judge.json", FIXTURES / "ledger.json", {})
    if not args.file:
        sys.exit("error: name a chapter file, or use --reference")
    path = Path(args.file).resolve()
    if args.pages:
        expected = vp.parse_page_list(args.pages)
    elif args.section:
        expected = vp.section_pages(args.section)
    else:
        sys.exit("error: say which pages the file must hold, with --section or --pages")
    label = shown(path)
    rdir = Path(args.readings) if args.readings else THESIS / "readings" / "rapidocr"
    return (label, path.read_text(encoding="utf-8"), expected, vp.load_readings(rdir, expected),
            Path(args.second) if args.second else THESIS / "readings" / "equations.json",
            Path(args.judge) if args.judge else THESIS / "readings" / "equations-judge.json",
            Path(args.ledger) if args.ledger else THESIS / "ledger" / f"{path.stem}.equations.json",
            tags_in_thesis(path, sections_map()))


EMPTY_LEDGER = {"settled": [], "kept": []}


def run_check(args):
    label, text, expected, ocr, spath, jpath, lpath, tags = resolve(args)
    empty = {"readings": {}}
    if args.reference:
        return label, check_fixture(text, ocr, load_json(spath, empty), load_json(jpath, empty),
                                    load_json(lpath, EMPTY_LEDGER), sections_map())
    return label, check_text(text, expected, ocr, load_json(spath, empty), load_json(jpath, empty),
                             load_json(lpath, EMPTY_LEDGER), sections_map(), tags)


# ----------------------------------------------------------------------------
# crops, merge, settle
# ----------------------------------------------------------------------------
def render_crop(doc, item):
    import pymupdf
    from PIL import Image
    pix = doc[item["pdf_index"]].get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
    page = Image.frombytes("L", (pix.width, pix.height), pix.samples)
    part = page.crop(tuple(item["box"]))
    z = ZOOM[item["kind"]]
    return part.resize((part.width * z, part.height * z), Image.LANCZOS) if z > 1 else part


def cmd_crops(args):
    import pymupdf
    label, text, expected, ocr, spath, jpath, lpath, tags = resolve(args)
    masters = [text]
    if args.reference and args.plants:
        masters += [planted for _, planted in apply_plants(text)]
    have = load_json(jpath if args.judge_set else spath, {"readings": {}})["readings"]
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(vp.PDF)
    seen = {}
    for master in masters:
        none = {"readings": {}}
        if args.reference:
            res = check_fixture(master, ocr, none, none, EMPTY_LEDGER, sections_map())
        else:
            res = check_text(master, expected, ocr, none, none, EMPTY_LEDGER, sections_map(),
                             tags)
        for it in res["items"]:
            if it["crop"] not in seen and (args.all or it["crop"] not in have):
                seen[it["crop"]] = it
    for cid, it in seen.items():
        render_crop(doc, it).save(out / f"{cid}.png")
    print(f"wrote {len(seen)} crops to {out}")
    return 0


def cmd_merge(args):
    label, text, expected, ocr, spath, jpath, lpath, tags = resolve(args)
    path = jpath if args.role == "judge" else spath
    data = load_json(path, {"prompt": PROMPT.relative_to(ROOT).as_posix(), "readings": {}})
    new = json.loads(Path(args.results).read_text(encoding="utf-8"))
    sha = hashlib.sha256(PROMPT.read_bytes()).hexdigest()
    for cid, latex in new.items():
        data["readings"][cid] = {"latex": latex, "model": args.model, "prompt_sha256": sha}
    data["readings"] = dict(sorted(data["readings"].items()))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                    newline="\n")
    print(f"{len(new)} readings merged into {shown(path)}")
    return 0


def verdict(item, judge):
    """The judge on one open formula: master, reading, split, or None (no judge reading)."""
    r = judge.get("readings", {}).get(item["crop"])
    if r is None:
        return None, None
    jt, jtags = reading_tokens(r["latex"], item["kind"])
    tags_ok = item["kind"] == "inline"
    if jt == item["tokens"] and (tags_ok or jtags == item["tags"]):  # guard: judge-master
        return "master", r["latex"]
    if "rtokens" in item and jt == item["rtokens"]:
        return "reading", r["latex"]
    return "split", r["latex"]


def cmd_settle(args):
    label, res = run_check(args)
    *_, jpath, lpath, _ = resolve(args)
    ledger = load_json(lpath, {"settled": [], "kept": []})
    if ledger_fails(ledger):
        print("the ledger is malformed; fix it first")
        return 1
    judge = load_json(jpath, {"readings": {}})
    added, person = 0, []
    for it in res["items"]:
        if not it.get("open"):
            continue
        v, latex = verdict(it, judge)
        if v == "master":
            ledger["settled"].append({
                "page": it["page"], "kind": it["kind"], "tag": it["name"],
                "master": render(it["tokens"]) + "".join(it["tags"]),
                "reading": render(it["rtokens"]) + "".join(
                    reading_tokens(it["reading"], it["kind"])[1]),
                "scan": "master", "by": "blind judge",
                "evidence": f"crop {it['crop']} read {latex!r}",
                "reason": "the judge read the crop exactly as the master has it"})
            added += 1
        else:
            person.append((it, v, latex))
    lpath.parent.mkdir(parents=True, exist_ok=True)
    lpath.write_text(json.dumps(ledger, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                     newline="\n")
    print(f"{added} disagreements settled by the blind judge and written to the ledger")
    for it, v, latex in person:
        why = {"reading": "the judge sides with the second reading",
               "split": "the judge agrees with neither", None: "no judge reading yet"}[v]
        print(f"PERSON {label} p. {it['page']} [{it['kind']} {it['name']}] crop {it['crop']}: "
              f"{why}" + (f", judge read {latex!r}" if latex else ""))
    print(f"{len(person)} for a person")
    return 1 if person else 0


# ----------------------------------------------------------------------------
# fixtures: the acceptance test
# ----------------------------------------------------------------------------
def apply_plants(text):
    plants = json.loads((FIXTURES / "plants.json").read_text(encoding="utf-8"))["plants"]
    pages, _ = vp.parse_pages(text)
    out = []
    for p in plants:
        a, b = pages[p["page"]]
        body = text[a:b]
        if body.count(p["find"]) != 1:
            sys.exit(f"error: plant {p['id']}: {p['find']!r} is not exactly once on p. {p['page']}")
        at = a + body.index(p["find"])
        out.append((p, text[:at] + p["replace"] + text[at + len(p["find"]):]))
    return out


def cmd_fixtures(args):
    text, ocr, sections = fixture_master(), fixture_ocr(), sections_map()
    second = load_json(FIXTURES / "readings.json", {"readings": {}})
    judge = load_json(FIXTURES / "judge.json", {"readings": {}})
    ledger = load_json(FIXTURES / "ledger.json", EMPTY_LEDGER)
    status = 0
    print("## The verified fixture: reference pages and p. 20's equations")
    clean = check_fixture(text, ocr, second, judge, ledger, sections)
    if report("fixture pages", clean) or clean["notes"]:
        status = 1
    raw = check_fixture(text, ocr, second, judge, EMPTY_LEDGER, sections)
    print("\n## Every formula: the master against the second reading, and the judge")
    print("| Page | Formula | Second reading agrees | Judge agrees with the master |")
    print("|---|---|---|---|")
    n_agree = n_judge = 0
    for it in raw["items"]:
        agree = not it.get("open")
        r = judge["readings"].get(it["crop"])
        jt = reading_tokens(r["latex"], it["kind"]) if r else None
        jok = jt is not None and jt[0] == it["tokens"] and (
            it["kind"] == "inline" or jt[1] == it["tags"])
        n_agree += agree
        n_judge += jok
        if r is None:
            status = 1
        print(f"| p. {it['page']} | {it['kind']} {it['name']} | {'yes' if agree else 'no'} | "
              f"{'yes' if jok else ('no reading' if r is None else 'no')} |")
    print(f"| **All** | {len(raw['items'])} | {n_agree} | {n_judge} |")
    print("\n## Planted errors")
    print("| Plant | Page | What was planted | Flagged by | Judge read | Verdict |")
    print("|---|---|---|---|---|---|")
    base = {format_fail("x", f) for f in clean["fails"]}
    for plant, planted in apply_plants(text):
        res = check_fixture(planted, ocr, second, judge, ledger, sections)
        new = [f for f in res["fails"] if format_fail("x", f) not in base]
        kinds = sorted({f["type"] for f in new})
        read, vs = "-", "-"
        asked = [f for f in new if "item" in f]
        if asked:
            v, latex = verdict(asked[0]["item"], judge)
            read = latex or "(none)"
            vs = {"master": "CONFIRMED the planted error", "reading": "sides with the scan",
                  "split": "split: to a person", None: "no judge reading"}[v]
            if v in ("master", None):
                status = 1
        elif new:
            vs = "not asked: a check that reads no crop"
        if not new:
            status = 1
        print(f"| {plant['id']} | {plant['page']} | {plant['note']} | "
              f"{', '.join(kinds) if new else 'NOT FLAGGED'} | `{read}` | {vs} |")
    print("\nfixtures " + ("passed" if status == 0 else "FAILED"))
    return status


# ----------------------------------------------------------------------------
# Self-test: every guard on synthetic inputs, no scan and no committed reading needed
# ----------------------------------------------------------------------------
def entry_template():
    """A well-formed settled ledger entry, for the self-test."""
    return {"page": "1", "kind": "display", "tag": "(2.1)", "master": "x", "reading": "y",
            "scan": "master", "by": "agent", "evidence": "t", "reason": "t"}


def self_check():
    """Each fail-closed case must trip its own guard (its FAIL type).

    Deleting a `# guard:` line, or making its condition never true, makes a case here fail.
    """
    import contextlib
    import io

    def must(cond, what):
        if not cond:
            sys.exit(f"self-check: {what}")
    # eq_tokens: scripts keep their position; layout spellings do not matter.
    t = lambda s: eq_tokens(s)[0]  # noqa: E731
    must(t("[K_{22}]") != t("[K^{22}]"), "a subscript and a superscript tokenise the same")
    must(t("[K_{21}][K_{12}]") != t("[K_{12}][K_{21}]"), "a subscript swap is invisible")
    must(t("[\\tilde{L}]") != t("[L]"), "a dropped tilde is invisible")
    must(t("[\\bar{K}]") == t("[\\overline{K}]"), "\\bar and \\overline differ")
    must(t("[T]^T") == t("[T]^{T}") == t("[T]^{\\mathrm{T}}"), "^T spellings differ")
    must(t("x_a^b") == t("x^b_a"), "stacked script order matters")
    must(t("\\left[ A \\right]") == t("[A]"), "\\left[ is not a bracket")
    must(t("\\begin{bmatrix} a \\\\ b \\end{bmatrix}") == t("\\left[\\begin{matrix} a \\\\ b "
                                                           "\\end{matrix}\\right]"),
         "bmatrix and \\left[ matrix differ")
    must(t("[K]^{-1}") != t("[K]^{1}") and t("[T]^T") != t("[T]"), "a lost minus or transpose")
    root = [("", "√("), ("", "T"), ("", ")"), ("", "b")]
    must(t("\\sqrt{T}b") == root and t("\\sqrt[3]Tb") == [("", "√[3](")] + root[1:],
         "the index of a root is not read as printed")
    must(t("x\\sqrt[3]{T}") != t("x^{3}\\sqrt{T}"), "a root's index reads as a superscript")
    must(eq_tokens("a \\tag{2.16}")[1] == ["(2.16)"], "the tag is not read")
    must(render(t("[K_{22}]^{-1}")) == "[K_{22}]^{-1}", "render is wrong")
    # row-entry: a bracket after a row break is an entry unless it holds a length.
    must(t("a \\\\ [K_{21}]") == t("a [K_{21}]") == t("a \\\\ {[K_{21}]}"),
         "case 'row-entry': a row's bracketed first entry is dropped")
    for entry in ("[0]", "[12]", "[1.5]", "[p]", "[m]", "[2pt x]", "[2 K]", "[+]"):
        must(t(f"a \\\\ {entry}") == t(f"a {entry}") and row_opens_on_bracket(f"a \\\\ {entry}"),
             f"case 'row-entry': a row's entry {entry} is read as a length")
    for length in ("[4pt]", " [ -1.5 em ]", "[.5ex]", "[+12mu]", "[1.mm]", "[2cm]", "[1in]",
                   "[3 pc]", "[12.5bp]"):
        must(t(f"a \\\\{length} b") == t("a b") and not row_opens_on_bracket(f"a \\\\{length} b"),
             f"case 'row-entry': the length {length} is read as an entry")
    must(row_opens_on_bracket("a \\\\\n [b]") and row_opens_on_bracket("a \\\\[b]")
         and not row_opens_on_bracket("a \\\\ {[b]}") and not row_opens_on_bracket("a \\[b")
         and not row_opens_on_bracket("a \\\\\\[b")
         and not row_opens_on_bracket("a \\\\[4pt] {[b]}")
         and row_opens_on_bracket("a \\\\[4pt] b \\\\ [c]"), "row_opens_on_bracket is wrong")
    must(not braces_balance("{a}}") and braces_balance("\\{a\\}{b}"), "brace counter is wrong")

    # A synthetic page: two prose lines, an inline formula, two display equations.
    def reading_for(rows, pdf_index=0):
        lines = []
        for text, box in rows:
            words, step = [], (box[2] - box[0]) / len(text)
            for m in re.finditer(r"\S+", text):
                words.append([m.group(0), [int(box[0] + m.start() * step), box[1],
                                           int(box[0] + m.end() * step), box[3]]])
            lines.append([{"text": text, "score": 1.0, "box": box, "words": words}])
        return {"page": "-", "pdf_index": pdf_index, "dpi": DPI, "size": [2550, 3300],
                "engine": "synthetic", "lines": lines, "dropped": []}
    page_a = ("From Eq. (2.1) we have the product $[K_{22}]$ and then\n\n"
              "$$[\\bar{K}] = [K_{12}][K_{21}] \\tag{2.1}$$\n\n"
              "$$[K_{22}] = [\\tilde{L}][\\tilde{L}]^{T} \\tag{2.2}$$\n")
    rows_a = [("From Eq. (2.1) we have the product [K22] and then", [450, 500, 2000, 560]),
              ("[K] = [K12][K21]", [900, 700, 1500, 760]), ("(2.1)", [1900, 700, 2050, 760]),
              ("[K22] = [L][L]T", [900, 900, 1450, 960]), ("(2.2)", [1900, 900, 2050, 960])]
    page_b = "Restated:\n\n$$[\\bar{K}] = [K_{12}][K_{21}] \\tag{2.1}$$\n"
    rows_b = [("Restated:", [450, 500, 750, 560]), ("[K] = [K12][K21]", [900, 700, 1500, 760]),
              ("(2.1)", [1900, 700, 2050, 760])]
    ocr = {"1": reading_for(rows_a), "2": reading_for(rows_b, 1)}
    sections = {"1": "Chapter II", "2": "Chapter III"}
    base = f"<!-- page 1 -->\n\n{page_a}\n<!-- page 2 -->\n\n{page_b}"
    blank = check_text(base, ["1", "2"], ocr, {"readings": {}}, {"readings": {}}, EMPTY_LEDGER,
                       sections)
    must(len(blank["items"]) == 4, f"expected 4 located formulas, got {len(blank['items'])}")
    must(all(f["type"] == "reading" for f in blank["fails"]),
         f"unexpected fails with no readings: {[f['type'] for f in blank['fails']]}")
    truth = {("1", "[K_{22}]"): "$[K_{22}]$",
             ("1", "(2.1)"): "[\\bar{K}] = [K_{12}][K_{21}] \\tag{2.1}",
             ("1", "(2.2)"): "[K_{22}] = [\\tilde{L}][\\tilde{L}]^T \\tag{2.2}",
             ("2", "(2.1)"): "[\\overline{K}]=[K_{12}][K_{21}]\\tag{2.1}"}
    second = {"readings": {}}
    for it in blank["items"]:
        key = (it["page"], it["name"] if it["kind"] == "display" else it["tex"])
        second["readings"][it["crop"]] = {"latex": truth[key]}
    clean = check_text(base, ["1", "2"], ocr, second, {"readings": {}}, EMPTY_LEDGER, sections)
    must(not clean["fails"], f"the clean synthetic case failed: {clean['fails']}")
    # greek: RapidOCR reads a printed sigma as `σ`, so the alignment matches the master's
    # `\sigma` as that glyph; spelled out as letters, it pulls the word before into the crop.
    gtext = "Normal stress $\\sigma_y$ and shear\n"
    gread = reading_for([("Normal stress σy and shear", [450, 500, 1230, 560])])
    stress = gread["lines"][0][0]["words"][1][1]
    got = check_text(f"<!-- page 1 -->\n\n{gtext}", ["1"], {"1": gread}, {"readings": {}},
                     {"readings": {}}, EMPTY_LEDGER, {"1": "Chapter IV"})["items"]
    must(len(got) == 1 and got[0]["box"][0] > stress[2],
         f"case 'greek': the crop of $\\sigma_y$ takes in the word before it: "
         f"{[(it['name'], it['box']) for it in got]} (`stress` ends at x {stress[2]})")
    # no-script: an inline formula with no script is read too, so its bar cannot go missing,
    # and dropping the bar must not take the formula off the list.
    ntext = "<!-- page 1 -->\n\nThe matrix $[\\bar{M}]$ is full\n"
    nread = {"1": reading_for([("The matrix [M] is full", [450, 500, 1110, 560])])}
    nargs = ({"readings": {}}, EMPTY_LEDGER, {"1": "Chapter II"})
    items = check_text(ntext, ["1"], nread, {"readings": {}}, *nargs)["items"]
    must([it["name"] for it in items] == ["$[\\bar{M}]$"],
         "case 'no-script': an inline formula with no script is not listed")
    barred = {"readings": {items[0]["crop"]: {"latex": "[\\bar{M}]"}}}
    must(not check_text(ntext, ["1"], nread, barred, *nargs)["fails"],
         "case 'no-script': the clean page fails")
    dropped = check_text(ntext.replace("\\bar{M}", "M"), ["1"], nread, barred, *nargs)["fails"]
    must([f["type"] for f in dropped] == ["inline"], "case 'no-script': a dropped bar passes")

    def sub(old, new, text=base, count=1):
        must(text.count(old) == count, f"bad case text {old!r}")
        return text.replace(old, new)
    kept = {"settled": [], "kept": [{"page": "1", "tag": "(2.1)", "master": "[K_{12}][K_{21}]",
                                     "reason": "t"}]}
    cases = [  # (case, FAIL type it must produce, master, ocr, ledger)
        ("compare", "display", sub("[\\tilde{L}][\\tilde{L}]", "[L][\\tilde{L}]"), ocr, None),
        ("compare-inline", "inline", sub("$[K_{22}]$", "$[K^{22}]$"), ocr, None),
        ("compare-tag", "display", sub("\\tag{2.2}", "\\tag{2.3}"), ocr, None),
        ("brace", "brace", sub("[K_{12}][K_{21}] \\tag{2.1}$$\n\n$$[K_{22}]",
                               "[K_{12}][K_{21] \\tag{2.1}$$\n\n$$[K_{22}]"), ocr, None),
        ("row", "row", sub("[K_{12}][K_{21}] \\tag{2.1}$$\n\n$$[K_{22}]",
                           "[K_{12}] \\\\ [K_{21}] \\tag{2.1}$$\n\n$$[K_{22}]"), ocr, None),
        ("dollar", "brace", sub("and then", "and $then"), ocr, None),
        ("restated", "restated", sub("Restated:\n\n$$[\\bar{K}] = [K_{12}][K_{21}]",
                                     "Restated:\n\n$$[\\bar{K}] = [K_{21}][K_{21}]"), ocr, None),
        ("restated-unknown", "tag", base.rsplit("\\tag{2.1}", 1)[0] + "\\tag{2.9}$$\n",
         ocr, None),
        ("tag-order", "tag", sub("\\tag{2.2}", "\\tag{2.0}"), ocr, None),
        ("tag-gap", "tag", sub("\\tag{2.2}", "\\tag{2.4}"), ocr, None),
        ("tag-first", "tag", sub("\\tag{2.1}$$\n\n$$[K_{22}]", "\\tag{2.5}$$\n\n$$[K_{22}]"),
         ocr, None),
        ("tag-form", "tag", sub("\\tag{2.2}", "\\tag{A}"), ocr, None),
        ("reference", "reference", sub("From Eq. (2.1)", "From Eq. (2.7)"), ocr, None),
        ("ocr-tag", "ocr-tag", base, {**ocr, "1": reading_for(rows_a[:4] + [
            ("(2.3)", [1900, 900, 2050, 960])])}, None),
        ("no-ocr", "reading", base, {"2": ocr["2"]}, None),
        ("locate", "locate", sub("and then\n\n", "and then\n\n$$[Q_{9}] = [Z] \\tag{2.15}$$\n\n"
                                 ).replace("\\tag{2.2}", "\\tag{2.16}").replace(
                                     "Eq. (2.1)", "Eq. (2.16)"), ocr, None),
        ("page-missing", "page", base.split("<!-- page 2")[0], ocr, None),
        ("kept", "kept", sub("[K_{12}][K_{21}]", "[K_{21}][K_{12}]", count=2), ocr, kept),
        ("ledger-invalid", "ledger", base, ocr, {"settled": [{"page": "1"}], "kept": []}),
        ("kept-invalid", "ledger", base, ocr, {"settled": [], "kept": [{"page": "1"}]}),
    ]
    for case, tag, text, o, led in cases:
        try:
            found = check_text(text, ["1", "2"], o, second, {"readings": {}},
                               led or EMPTY_LEDGER, sections)["fails"]
        except Exception as err:  # a missing guard can also show up as a crash
            sys.exit(f"self-check: case '{case}' crashed instead of failing cleanly: {err!r}")
        types = {f["type"] for f in found}
        must(tag in types, f"case '{case}' was accepted (failures: "
                           f"{[(f['type'], f.get('detail') or f.get('master')) for f in found]})")
    # ledger-by: the three settlers the prose check knows, and no other value (SE-38).
    for by in ("blind judge", "person", "agent"):
        must(not ledger_fails({"settled": [{**entry_template(), "by": by}]}),
             f"case 'ledger-by': an entry by {by!r} was refused")
    for by in ("x", ["agent"], None):
        found = ledger_fails({"settled": [{**entry_template(), "by": by}]})
        want = f"settled entry 0 is by {by!r}, not one of agent, blind judge, person"
        must([(f["page"], f["type"], f["detail"]) for f in found] == [("1", "ledger", want)],
             f"case 'ledger-by': an entry by {by!r} gave {found}")
    # The tag-gap guard applies only where the file holds every page between: page 3 missing.
    gap_ok = check_text(base.replace("<!-- page 2 -->", "<!-- page 4 -->").replace(
        "Restated:", "Later:"), ["1", "4"], {"1": ocr["1"], "4": ocr["2"]}, second,
        {"readings": {}}, EMPTY_LEDGER, {"1": "Chapter II", "3": "Chapter II",
                                        "4": "Chapter II"})
    must(not [f for f in gap_ok["fails"] if f["type"] == "tag"],
         f"a gap across a page the file lacks failed: {gap_ok['fails']}")
    # restated-index: page 2 (Chapter III) as a chapter file of its own, restating Eq. (2.1)
    # that the Chapter II file (page 1) defines. Correct passes; changed fails `restated`; a
    # number no file defines fails `tag`.
    file_a, file_b = base.split("<!-- page 2 -->")
    file_b = "<!-- page 2 -->" + file_b
    index = tags_in_text(file_a, "ch2.md", sections)
    must(index.get("(2.1)", (0, 0, None))[2] == eq_tokens("[\\bar{K}] = [K_{12}][K_{21}]")[0],
         "tags_in_text did not index Eq. (2.1) with its tokens")

    def cross(text, idx):
        return check_text(text, ["2"], {"2": ocr["2"]}, second, {"readings": {}}, EMPTY_LEDGER,
                          sections, idx)["fails"]
    found = cross(file_b, index)
    must(not found, f"case 'restated-index': a correct cross-file restatement failed: {found}")
    found = cross(file_b.replace("[K_{12}][K_{21}]", "[K_{21}][K_{21}]"), index)
    must(any(f["type"] == "restated" for f in found),
         f"case 'restated-index': a changed cross-file restatement was accepted: {found}")
    found = cross(file_b, {})
    must(any(f["type"] == "tag" for f in found),
         "case 'restated-index': a restatement no file defines was accepted")
    # restated-kept: a restatement printed unlike its first appearance passes when a `kept`
    # entry for that page and tag pins exactly the differing piece; a kept entry for another
    # tag, another page, or a different piece does not excuse it.
    odd = sub("Restated:\n\n$$[\\bar{K}] = [K_{12}][K_{21}]",
              "Restated:\n\n$$[\\bar{K}] = [K_{12}]|K_{21}]")
    res = check_text(odd, ["1", "2"], ocr, second, {"readings": {}}, EMPTY_LEDGER, sections)
    piece = next(f["master"] for f in res["fails"] if f["type"] == "restated")
    pin = {"page": "2", "tag": "(2.1)", "master": piece, "reason": "t"}
    must(render(eq_tokens(pin["master"])[0]) == piece, f"bad restated-kept pin {piece!r}")
    for led, want in (({"settled": [], "kept": [pin]}, False),
                      ({"settled": [], "kept": [{**pin, "tag": "(2.2)"}]}, True),
                      ({"settled": [], "kept": [{**pin, "page": "1"}]}, True),
                      ({"settled": [], "kept": [{**pin, "master": "|K_{21}]"}]}, True)):
        found = check_text(odd, ["1", "2"], ocr, second, {"readings": {}}, led,
                           sections)["fails"]
        got = any(f["type"] == "restated" for f in found)
        must(got == want, f"case 'restated-kept': kept {led['kept']} gave restated={got}")
    # restated-kept-cut: a difference beside a fraction gives a piece cut inside it, such as
    # `B--\\frac{1`, which the parser cannot read. The pin holds it as written, or as LaTeX
    # that renders the same, and fails once the piece goes.
    def cut(first, again, master):
        two = (base.replace("[\\bar{K}] = [K_{12}][K_{21}] \\tag{2.1}", first + " \\tag{2.1}", 1)
               .replace("[\\bar{K}] = [K_{12}][K_{21}]", again))
        kept = [{"page": "2", "tag": "(2.1)", "master": master, "reason": "t"}] if master else []
        return [(f["type"], f.get("master")) for f in check_text(
            two, ["1", "2"], ocr, second, {"readings": {}}, {"settled": [], "kept": kept},
            sections)["fails"] if f["type"] in ("restated", "kept")]
    for form, was, now, piece, pins in (
            ("A = B %s \\frac{1}{2} C + D", "-", "- -", "A=B--\\frac{1", ["A=B--\\frac{1"]),
            ("A = C + [K_{12}%s]", "r", "", "K_{12}]",
             ["K_{12}]", "K_{1 2} ]"]),
            ("A + \\frac{3}{2} n^2%s - r + C", "r", "", "}n^{2}-r+", ["}n^{2}-r+"])):
        got = cut(form % was, form % now, None)
        must(got == [("restated", piece)], f"case 'restated-kept-cut': the piece is {got}")
        for master in pins:
            got = cut(form % was, form % now, master)
            must(got == [], f"case 'restated-kept-cut': the pin {master!r} left {got}")
            got = cut(form % was, form % was, master)
            must(got == [("kept", None)],
                 f"case 'restated-kept-cut': {master!r} gone from the page gave {got}")
    # A cut pin parses to `abcn-r`, which the first printing holds too: once the restatement
    # is changed to it, the pin must fail. A brace the page prints needs its backslash.
    for was, now, piece, pin in (
            ("A \\frac{E}{a b c n - r}", "A \\frac{E}{a b c} n - r", "abc}n-r", "abc}n-r"),
            ("A = x = a b c", "A = x = \\{ a b c \\}", "=x={abc}",
             "=x=\\{abc\\}")):
        got = [cut(was, now, None), cut(was, now, pin), cut(was, was, pin)]
        must(got == [[("restated", piece)], [], [("kept", None)]],
             f"case 'restated-kept-cut': the pin {pin!r} gave {got}")
    got = cut("A = x = a b c", "A = x = \\{ a b c \\}", "=x={abc}")
    must(("restated", "=x={abc}") in got, f"case 'kept-whole': an unescaped brace pin gave {got}")
    half = eq_tokens("a\\frac{1}{2}")[0]
    must([_prints(half, x) for x in ("\\frac{", "1}{2", "2}", "a}", "")]
         == [True, True, True, False, False], "case 'restated-kept-cut': _prints is wrong")
    # restated-kept-once: one pin excuses one occurrence. A restatement with the same
    # difference twice, far enough apart to give two windows, fails with one pin and
    # passes with two.
    unit = "[A][B][C] + [K_{12}][K_{21}] + [D][E][F]"
    twice = (base.replace("[\\bar{K}] = [K_{12}][K_{21}]",
                          f"[\\bar{{K}}] = {unit} + {unit}"))
    twice_odd = sub("Restated:\n\n$$[\\bar{K}] = " + f"{unit} + {unit}",
                    "Restated:\n\n$$[\\bar{K}] = " + f"{unit} + {unit}".replace(
                        "[K_{12}][K_{21}]", "[K_{12}]|K_{21}]"), text=twice)
    res = check_text(twice_odd, ["1", "2"], ocr, second, {"readings": {}}, EMPTY_LEDGER,
                     sections)
    pieces = [f["master"] for f in res["fails"] if f["type"] == "restated"]
    must(len(pieces) == 2 and pieces[0] == pieces[1],
         f"case 'restated-kept-once': expected two identical windows, got {pieces}")
    one = {"page": "2", "tag": "(2.1)", "master": pieces[0], "reason": "t"}
    for pins, want in (([one], 1), ([one, one], 0)):
        found = check_text(twice_odd, ["1", "2"], ocr, second, {"readings": {}},
                           {"settled": [], "kept": pins}, sections)["fails"]
        got = sum(f["type"] == "restated" for f in found)
        must(got == want, f"case 'restated-kept-once': {len(pins)} pin(s) left {got} "
                          f"restated failure(s), expected {want}")
    # restated-kept-twice: a page that restates a tag twice with the same difference needs a
    # pin for each restatement; one pin excuses one of them, not both.
    again = "\n\nAgain:\n\n$$[\\bar{K}] = [K_{12}]|K_{21}] \\tag{2.1}$$\n"
    two_odd = odd.rstrip("\n") + again
    res = check_text(two_odd, ["1", "2"], ocr, second, {"readings": {}}, EMPTY_LEDGER,
                     sections)
    pieces = [f["master"] for f in res["fails"] if f["type"] == "restated"]
    must(len(pieces) == 2 and pieces[0] == pieces[1],
         f"case 'restated-kept-twice': expected two identical restated windows, got {pieces}")
    one = {"page": "2", "tag": "(2.1)", "master": pieces[0], "reason": "t"}
    for pins, want in (([one], 1), ([one, one], 0)):
        found = check_text(two_odd, ["1", "2"], ocr, second, {"readings": {}},
                           {"settled": [], "kept": pins}, sections)["fails"]
        got = sum(f["type"] == "restated" for f in found)
        must(got == want, f"case 'restated-kept-twice': {len(pins)} pin(s) left {got} "
                          f"restated failure(s), expected {want}")
    # reference-group: "Eq. (2.1)" names the group when only (2.1a), (2.1b) exist; a
    # reference to a lettered tag, or to a group nothing defines, still fails.
    grouped = base.replace("\\tag{2.1}", "\\tag{2.1a}").replace("\\tag{2.2}", "\\tag{2.1b}")
    found = check_text(grouped, ["1", "2"], ocr, second, {"readings": {}}, EMPTY_LEDGER,
                       sections)["fails"]
    must(not [f for f in found if f["type"] == "reference"],
         f"case 'reference-group': a reference to a group failed: {found}")
    for bad in ("From Eq. (2.1c)", "From Eq. (2.3)"):
        found = check_text(grouped.replace("From Eq. (2.1)", bad), ["1", "2"], ocr, second,
                           {"readings": {}}, EMPTY_LEDGER, sections)["fails"]
        must(any(f["type"] == "reference" for f in found),
             f"case 'reference-group': {bad!r} was accepted")
    numbered = base.replace("\\tag{2.1}", "\\tag{2.12}").replace("\\tag{2.2}", "\\tag{2.13}")
    found = check_text(numbered, ["1", "2"], ocr, second, {"readings": {}}, EMPTY_LEDGER,
                       sections)["fails"]
    must(any(f["type"] == "reference" for f in found),
         "case 'reference-group': Eq. (2.1) was taken for the group of (2.12) and (2.13)")
    # appendix-tag: Appendix A numbers its equations (A.1), (A.2), and every tag rule, the
    # references and the margin numbers hold for them as they do for a chapter's.
    def lettered(text):
        return re.sub(r"\b2\.(\d)", r"A.\1", text)

    aocr = {"1": reading_for([(lettered(x), box) for x, box in rows_a]),
            "2": reading_for([(lettered(x), box) for x, box in rows_b], 1)}
    asecond = {"readings": {k: {"latex": lettered(v["latex"])}
                            for k, v in second["readings"].items()}}
    abase = lettered(base)
    must([parse_tag(x) for x in ("(2.30b)", "(A.1)", "(A)", "(AB.1)")]
         == [(2, 30, "b"), ("A", 1, ""), None, None],
         "case 'appendix-tag': parse_tag reads an equation number wrongly")

    def appendix(text, readings=aocr, first="Appendix A"):
        return check_text(text, ["1", "2"], readings, asecond, {"readings": {}}, EMPTY_LEDGER,
                          {"1": first, "2": "Appendix B"})["fails"]
    found = appendix(abase)
    must(not found, f"case 'appendix-tag': a clean appendix failed: {found}")
    must(set(tags_in_text(abase, "a.md", {"1": "Appendix A", "2": "Appendix B"}))
         == {"(A.1)", "(A.2)"}, "case 'appendix-tag': the index lacks the appendix's equations")
    must(chapter_of("1", {"1": "Appendix D"}) == "D" and TAG_WORD.fullmatch("(D.1)")
         and parse_tag("(D.1)") == ("D", 1, ""),
         "case 'appendix-tag': only the first appendices' letters are read")
    margin = {**aocr, "1": reading_for([(lettered(x), box) for x, box in rows_a[:4]]
                                       + [("(A.3)", [1900, 900, 2050, 960])])}
    for what, tag, found in (
            ("a gap", "tag", appendix(sub("\\tag{A.2}", "\\tag{A.4}", abase))),
            ("a first number other than 1", "tag", appendix(sub(
                "\\tag{A.1}$$\n\n$$[K_{22}]", "\\tag{A.5}$$\n\n$$[K_{22}]", abase))),
            ("another appendix's letter", "tag", appendix(abase, first="Appendix B")),
            ("a reference to no equation", "reference",
             appendix(sub("From Eq. (A.1)", "From Eq. (A.7)", abase))),
            ("a margin number the master lacks", "ocr-tag", appendix(abase, margin))):
        must(any(f["type"] == tag for f in found), f"case 'appendix-tag': {what} was accepted")
    # ledger-page: an entry on a page no checked file holds fails, settled or kept; the same
    # entry passes when another file sharing the ledger holds that page.
    stray_settled = {**entry_template(), "page": "83"}
    stray_kept = {"page": "83", "tag": "(2.1)", "master": "[K_{12}]", "reason": "t"}
    for led in ({"settled": [stray_settled], "kept": []}, {"settled": [], "kept": [stray_kept]}):
        found = check_text(base, ["1", "2"], ocr, second, {"readings": {}}, led, sections)["fails"]
        must(any(f["type"] == "ledger" for f in found),
             f"case 'ledger-page': an entry on a page no file holds was accepted: {led}")
        found = check_text(base, ["1", "2"], ocr, second, {"readings": {}}, led, sections,
                           other_pages={"83"})["fails"]
        must(not found, f"case 'ledger-page': an entry another file holds failed: {found}")
    # tag-first and tag-order, each on its own so no other tag rule covers for it: a chapter
    # whose first page the file holds starts at (2.1); and across a page the file lacks (so
    # no gap rule applies), a new number must still rise.
    one = "<!-- page 1 -->\n\n$$[A] = [B] \\tag{2.5}$$\n"
    found = check_text(one, ["1"], {}, second, {"readings": {}}, EMPTY_LEDGER,
                       {"1": "Chapter II"})["fails"]
    must(any(f["type"] == "tag" for f in found), "case 'tag-first' was accepted")
    two = one + "\n<!-- page 3 -->\n\n$$[C] = [D] \\tag{2.3}$$\n"
    found = check_text(two, ["1", "3"], {}, second, {"readings": {}}, EMPTY_LEDGER,
                       {"0": "Chapter II", "1": "Chapter II", "2": "Chapter II",
                        "3": "Chapter II"})["fails"]
    must(any(f["type"] == "tag" for f in found), "case 'tag-order' was accepted")
    # ocr-ref: a cross-reference that ends a prose line at the right margin is not a number.
    prose_ref = reading_for(rows_a + [("as is shown in Eq. (2.2)", [1300, 1100, 2100, 1160])])
    found = check_text(base, ["1", "2"], {**ocr, "1": prose_ref}, second, {"readings": {}},
                       EMPTY_LEDGER, sections)["fails"]
    must(not [f for f in found if f["type"] == "ocr-tag"],
         f"case 'ocr-ref': a prose cross-reference counted as an equation number: {found}")
    # anchor: an equation whose line RapidOCR misread is still found by its number.
    garbled = reading_for(rows_a[:3] + [("q" * 40 + " (2.2)", [300, 900, 2050, 960])])
    found = check_text(base, ["1", "2"], {**ocr, "1": garbled}, second, {"readings": {}},
                       EMPTY_LEDGER, sections)["fails"]
    must(not [f for f in found if f["type"] == "locate"],
         f"case 'anchor': a misread equation line was not found by its number: {found}")
    # no-second: a formula with no second reading fails closed.
    must(any(f["type"] == "reading" for f in blank["fails"]), "case 'no-second' was accepted")
    # settled: a ledger entry settles exactly its pinned disagreement; an edit reopens it.
    broken = sub("[\\tilde{L}][\\tilde{L}]", "[L][\\tilde{L}]")
    res = check_text(broken, ["1", "2"], ocr, second, {"readings": {}}, EMPTY_LEDGER, sections)
    it = next(f["item"] for f in res["fails"] if "item" in f)
    entry = {"page": "1", "kind": "display", "tag": "(2.2)",
             "master": render(it["tokens"]) + "(2.2)", "reading": render(it["rtokens"]) + "(2.2)",
             "scan": "master", "by": "agent", "evidence": "t", "reason": "t"}
    led = {"settled": [entry], "kept": []}
    read = {"readings": {it["crop"]: {"latex": "x"}}}
    must(not check_text(broken, ["1", "2"], ocr, second, read, led,
                        sections)["fails"], "case 'settled' did not settle its entry")
    must(check_text(sub("[L][\\tilde{L}]", "[L][L]", broken), ["1", "2"], ocr, second,
                    read, led, sections)["fails"],
         "case 'settled': an edit to the equation stayed settled")
    # judge-first: an agent's entry whose crop the judge never read fails (SE-65).
    got = check_text(broken, ["1", "2"], ocr, second, {"readings": {}}, led, sections)["fails"]
    want = {"page": "1", "type": "ledger", "where": "(2.2)",
            "detail": f"(2.2): {vp.unread(entry, it['crop'], {'readings': {}})}"}
    must([dict(f) for f in got] == [want], f"case 'judge-first' gave {got}")
    # judge-master: the judge settles only on an exact match with the master.
    for latex, want in (("[K_{22}] = [L][\\tilde{L}]^T \\tag{2.2}", "master"),
                        ("[K_{22}] = [\\tilde{L}][\\tilde{L}]^T \\tag{2.2}", "reading"),
                        ("[K_{22}] = [L][L]^T \\tag{2.2}", "split"),
                        ("[K_{22}] = [L][\\tilde{L}]^T \\tag{2.3}", "split")):
        got, _ = verdict(it, {"readings": {it["crop"]: {"latex": latex}}})
        must(got == want, f"case 'judge-master' read {latex!r} as {got}, not {want}")
    # merge-outside: a readings file outside the repo is written and printed as given.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "results.json").write_text('{"c1": "x"}', encoding="utf-8")
        args = argparse.Namespace(results=str(tmp / "results.json"), model="m", role="judge")
        real = real_resolve = globals()["resolve"]
        out = io.StringIO()
        globals()["resolve"] = lambda a: (None, None, None, None, tmp / "second.json",
                                          tmp / "judge.json", None, None)
        try:
            with contextlib.redirect_stdout(out):
                code = cmd_merge(args)
        finally:
            globals()["resolve"] = real
        must(code == 0 and str(tmp / "judge.json") in out.getvalue()
             and "c1" in (tmp / "judge.json").read_text(encoding="utf-8"),
             f"case 'merge-outside' gave {code}, {out.getvalue()!r}")
    # shown: inside the repo a path prints relative, outside as given (resolve's label too).
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "c.md").write_text("<!-- page 1 -->\n", encoding="utf-8")
        real = globals()["tags_in_thesis"], vp.load_readings
        globals()["tags_in_thesis"], vp.load_readings = (lambda *a: {}), (lambda *a: {})
        try:
            labels = [resolve(argparse.Namespace(
                reference=False, file=f, pages="1", section=None, readings=None, second=None,
                judge=None, ledger=None))[0] for f in (str(tmp / "c.md"),
                                 str(ROOT / "thesis" / "00-front-matter.md"))]
        finally:
            globals()["tags_in_thesis"], vp.load_readings = real
        must(labels == [str(tmp / "c.md"), "thesis/00-front-matter.md"],
             f"case 'shown' printed {labels}")
        real_root, real_prompt = globals()["ROOT"], globals()["PROMPT"]
        (tmp / "prompt.md").write_text("p", encoding="utf-8")
        globals().update(ROOT=tmp, PROMPT=tmp / "prompt.md")
        (tmp / "results.json").write_text('{"c1": "x"}', encoding="utf-8")
        args = argparse.Namespace(results=str(tmp / "results.json"), model="m", role="judge")
        globals()["resolve"] = lambda a: (None, None, None, None, tmp / "i.json",
                                          tmp / "i.json", None, None)
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                cmd_merge(args)
        finally:
            globals().update(ROOT=real_root, PROMPT=real_prompt)
            globals()["resolve"] = real_resolve
        must(out.getvalue() == "1 readings merged into i.json\n",
             f"case 'merge-inside' printed {out.getvalue()!r}")
    # exit: a FAIL exits 1, a clean result 0.
    for r, want in ((res, 1), (clean, 0)):
        with contextlib.redirect_stdout(io.StringIO()):
            code = report("t", r)
        must(code == want, f"case 'exit' exited {code}, not {want}")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--self-test", action="store_true", help="run only the self-test")
    sp = ap.add_subparsers(dest="cmd")
    for name in ("check", "crops", "settle", "merge"):
        p = sp.add_parser(name)
        if name == "merge":
            p.add_argument("results", help="JSON {crop id: LaTeX} from a reading run")
            p.add_argument("--model", required=True)
            p.add_argument("--as", dest="role", choices=("second", "judge"), required=True)
        if name in ("check", "settle"):
            p.add_argument("file", nargs="?", help="the chapter file (the master)")
        else:
            p.add_argument("--file", help="the chapter file (the master)")
        p.add_argument("--reference", action="store_true",
                       help="use the fixture pages and tests/equations/")
        p.add_argument("--section")
        p.add_argument("--pages")
        p.add_argument("--readings", help="folder of RapidOCR readings")
        p.add_argument("--second", help="the second readings file")
        p.add_argument("--judge", help="the judge readings file")
        p.add_argument("--ledger")
        if name == "crops":
            p.add_argument("outdir")
            p.add_argument("--plants", action="store_true")
            p.add_argument("--all", action="store_true")
            p.add_argument("--judge-set", action="store_true",
                           help="skip crops the judge has read, not the second reader")
        if name == "check":
            p.add_argument("-v", "--verbose", action="store_true")
    sp.add_parser("fixtures")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    self_check()
    if args.self_test or not args.cmd:
        print("self-test passed")
        return 0
    if args.cmd == "check":
        label, res = run_check(args)
        return report(label, res, args.verbose)
    return {"crops": cmd_crops, "settle": cmd_settle, "merge": cmd_merge,
            "fixtures": cmd_fixtures}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
