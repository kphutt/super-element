# Validation system (SE-5)

The chapter pass (SE-4) will turn 313 scanned pages into Markdown, LaTeX, tables, crops and
JSON models. This is the design for the command that says whether each of those matches the
scan, so a file or model can be called verified. It covers what must be caught, what each check
compares against, how a mismatch is reported, what tools were looked at first, and the order of
building. The first piece, `tools/measure.py`, shipped with this design; the one command,
`tools/validate.py`, is phase 4.

## The problem in one paragraph

The scan has no text layer, so the scan's pixels are the only ground truth, and every text
we hold is somebody's reading of them. One reading cannot check itself. So every check below is
one of three kinds: a **measurement** (code reads the pixels directly: geometry, crop bounds), a
**second independent reading** that must agree with the master (RapidOCR, which shares nothing
with the vision model, or a second vision reading from a different context), or an
**internal consistency** rule the thesis itself obeys (equation numbers rise, a heading matches
the table of contents). Where none of those decides, a person or a vision judge looks, and the
result is written down so it is never asked twice.

## Requirements: what must be caught

The defect shapes come from [the brainstorm](brainstorm.md), the 18 issues SE-1 found in
[the conversion sample](../../conversion-sample.md), and the SE-2 errors in [ocr-ab.md](ocr-ab.md).

| Content | Must catch | Ground truth, given no text layer |
|---|---|---|
| Prose | Wrong, missing or extra characters (punctuation included, SE-1 issues 1 to 3); a skipped or repeated line; invented text; a typo silently fixed; a wrong line-end hyphen join | The scan, read twice: the vision master and RapidOCR. The five hand-checked reference pages are the gold set that measures the check itself |
| Inline and display equations | A symbol "correction" such as swapped subscripts (issue 4); a dropped tilde or overbar (issue 5); a wrong or missing equation number; a lost minus, transpose or inverse | The scan's equation band, read a second time on its own, cropped, so the reader cannot lean on what the maths should be. Equation numbers and repeated equations are checked against each other |
| Tables, with their numbers | A wrong digit, sign or decimal mark; a cell in the wrong row or column; a header or caption reworded (issues 13 to 15); a table split from its header | The table crop, read by RapidOCR (its strength is digits) and compared cell by cell. Every number must agree exactly |
| Figure and table crops | A crop that clips content (brainstorm); a crop from the wrong page or edited; a label from a neighbouring part swept in (B1/B2, brainstorm); a caption that differs from the list of figures | The page rendered at 300 DPI: a crop must be its exact pixels at recorded coordinates, and no ink may run across its edge |
| Finite-element diagram models (JSON) | Estimated instead of measured geometry, 20% to 41% short (issues 7, 8, 11, 16, 18); wrong node count; a missing feature such as the axis sign (issue 12); a dimension on the wrong line (issue 9); dashed drawn solid | The pixels: line centres and dot centroids measured by code, with the unit and rounding rule `tools/digitize.py` states. Text labels (node numbers, type codes, NCOPL values) are a reading, checked like prose |
| FORTRAN listing (Appendix D) | Any character that differs, since it must be verbatim: O for 0, I for 1, a lost column, a dropped card | The print grid of the sideways pages, a blind second reading, and the name and number printed on every card |
| Headings and structure | A heading number "corrected" by every engine at once ("2,6.1" read as "2.6.1"); a heading at the wrong level or page; a missing section; a reworded title | The table of contents (already transcribed in `tools/check_toc.py`), the page map, and the separator shapes in the scan itself |

Two cross-cutting requirements:

- **Common-mode errors.** SE-2 showed all three engines writing "2.6.1" where the page prints
  "2,6.1". Agreement between readings is not proof. The check needs something that does not
  read text at all for the cases where readers share a prior: measuring the shape of a
  separator, and comparing numbers that the thesis repeats.
- **Coverage.** A check that silently skips a page or a model is worse than none. Every page
  in the page map, every crop and every model must be accounted for, and anything the system
  cannot check fails rather than passes (fail closed).

## Design: how each type is checked

"Auto" is code with no judgement. "Second reading" compares the master with an independent
reading and flags every disagreement. "Look" is a person or a vision judge, used only where the
first two cannot decide, and its answer is recorded.

| Content | Auto | Second reading | Look |
|---|---|---|---|
| Prose | Every page in the page map has a page marker in its chapter file; character counts per page within a band of RapidOCR's | RapidOCR outside equations, aligned per page by edit distance with the `tools/ocr_ab.py` glyph rules. Every RapidOCR line of 20 or more characters must align, which catches a skipped line | A blind vision judge first (see below); a person sees only what the judge cannot settle |
| Equations | LaTeX braces balance; `\tag{}` numbers rise through a chapter with no gap; an equation restated later (Eqs. (2.16) and (2.17) on p. 20 and p. 38) has the same glyph string each time; every "Eq. (n)" in the text has a tag; RapidOCR finds the same tag numbers at the right margin of the page | A second vision reading of each display equation's band crop alone, with no surrounding prose, compared glyph by glyph with `latex_glyphs` | Each disagreement, plus the equation rendered beside its crop |
| Tables | Every row has the header's cell count; numeric cells parse | RapidOCR on the crop, boxes grouped into rows by height, numbers compared exactly per row | Each disagreement |
| Crops | Exact pixels of the page region at the pinned coordinates (`measure.py` does this for every crop in `figures/`); no ink component crosses the crop edge; one crop per entry in the list of figures and tables | RapidOCR reads the caption in the crop; it must match the master's caption | None needed |
| FE models | `tools/measure.py --check`: every line, node, mark, axis sign and band dimension against the pixels | RapidOCR on the crop for node numbers, type codes and NCOPL values, compared with the model's labels | The model overlaid on its crop, kept as a review image |
| FORTRAN | Each card's printed name and number follow the card before; only digits in the label columns | Each character on its own cell of the straightened print grid, by ink and by shape; a blind vision reading compared character by character, spaces left out | Each disagreement |
| Headings | Each table-of-contents entry is a heading in its chapter file, on the page the page map gives; numbers rise | None that is independent enough (all engines agree on "2.6.1") | Differences from the table of contents need a ledger entry with the scan evidence |
| Separators | The dot or comma between digits in a heading number, an equation tag or a decimal is classified by its shape in the pixels: a comma has a tail below the baseline, a full stop does not | Not a reading | Only where the shape is ambiguous |

### The second readings are committed files

RapidOCR needs onnxruntime and about a second a page; a vision reading costs tokens. Neither
belongs inside a check that runs often. So each second reading is produced once by an explicit
command and committed as a file next to the master, the way
[`ocr-ab/rapidocr/`](ocr-ab/rapidocr/) already is. The check itself then needs only the
standard library and the files in the repository. A reading is regenerated when its engine,
its settings or the page changes, never edited by hand.

### Who settles a prose disagreement

The count decides this. Outside displayed equations RapidOCR made 34 errors over the five
reference pages ([ocr-ab.md](ocr-ab.md): 25 in words, 7 in punctuation, 2 in inline math),
about 7 a page. Over the thesis that is roughly 2,000 disagreements, nearly all scan specks.
A person cannot look at 2,000 crops, and punctuation must still be checked, so the specks
cannot simply be filtered out.

So the default settler is a **blind third reading**. For each disagreement span, a fresh
vision context reads only the zoomed crop of that span. It sees neither the master nor
RapidOCR's text, so it cannot copy either. Its reading is committed as a file, like the other
readings. When it matches one side exactly, the ledger entry is written automatically, naming
the judge as the evidence. A person sees only a three-way split, or a case where the judge
sides against the master. Phase 2 measures whether this can be trusted (see the plan).

The risk is that the judge shares a model family with the master, so on a span where both
lean the same way it could confirm a real error. It rules only where an independent engine
already disagrees, it reads blind, and the separator-shape check guards the "2,6.1" kind of
error without reading text at all.

### Page markers

To compare a page of the master with a page of the scan, the chapter file must say where each
page starts. SE-4 writes an HTML comment at each page break, for example `<!-- page 38 -->`,
using the printed page number. It does not render, so the delivery formats are unchanged. This
is the one rule phase 2 adds to the chapter pass; phase 3 adds the shape of equations and
tables (see its Decisions and `AGENTS.md`).

The marker is exact: `<!-- page 38 -->`, or a lower-case roman numeral in the front matter
(`<!-- page xiv -->`), on the page's first line, before anything printed on that page. A page
with no printed number, the cover or a divider, is marked by its PDF index in the page map,
`<!-- page idx 20 -->` (SE-31, see [its proof](#proof-for-se-31-pages-with-no-printed-number)).
The check fails on text before the first marker, a page marked twice or out of order, a comment
that starts `<!-- page` but is not exactly a marker, a comment never closed, a page the
section holds that has no marker, and a marker for a page outside the section. Which pages a
file must hold comes from `source/page-map.json` (`--section "Chapter II"`) or a list
(`--pages 11-33`); the check will not run without one, so a missing page cannot go unnoticed.

### How a mismatch is reported

Every check prints one line per mismatch in a single shape:

```
FAIL thesis/03-panel-super-element.md p. 38 [equation (2.17)] master "[K21]...[K12]" vs second reading "[K12]...[K21]"
```

That is: the file, the printed page (or model and field), the content type and where in it,
the master's text or value, and what the scan or the other reading shows. `--verbose` adds the
passing values. The command exits 1 if any line says FAIL, and 0 otherwise.

A disagreement that a person or vision judge has settled goes into a **ledger** file, one per
chapter, committed beside the master: the page, the span as the master has it, the other
reading, which one the scan supports, and a one-line reason. An entry pins the master span it
settled, so if that text changes the entry no longer matches and the disagreement fires again.
A known typo that the master keeps on purpose, such as the "2,6.1" heading or the last term of
Eq. (2.17), gets a ledger entry too, and the check then guards it: a later "fix" fails.

Each settled entry, in every ledger, says who settled it, in its `by` field, one of three values:
`blind judge` (the judge read the crop exactly as the master has it, written by `settle`),
`person` (a person looked at the crop), or `agent` (an agent read the crops after the judge
split, which is not a person). Any other value fails the ledger. An `agent` entry still needs a
person to confirm it (see Limits), and it fails when the judge file has no reading of its crop,
so an agent never settles a crop the blind judge has not read (SE-65).

### What "verified" means

- **A model** is verified when `tools/measure.py --check` passes on it and its text labels
  agree with the second reading. The `verified` field in the JSON is a claim the check
  enforces: a model marked verified that the script cannot measure fails, and so does a model
  with a field the script does not know (fail closed).
- **A chapter file** is verified when the validation command exits 0 on it at its current
  content: every page present, every automatic check passing, every second-reading
  disagreement either gone or settled in the ledger. This status is derived, not stored, so it
  cannot go stale.
- **A crop** is verified when it is the exact page region at its recorded coordinates and no
  ink crosses its edge.

## Prior art

Looked at before building anything. The constraints: installed wheels-only and pinned by hash,
no release newer than 7 days, little to install, and it must work without a text layer and
with LaTeX in the text. PyPI facts were read from PyPI's JSON API on 2026-11-29.

| Tool | What it is | Verdict |
|---|---|---|
| ISRI OCR evaluation tools (ocreval) | The classic C tools for character and word accuracy, from the 1990s UNLV tests, kept up on GitHub | Rejected as a dependency: built from C source, no wheel, no notion of LaTeX. Its method (character accuracy by class, a confusion list) is what `tools/ocr_ab.py` already does |
| dinglehopper | OCR-D's ground-truth evaluator: CER and WER over Unicode grapheme clusters, with a side-by-side HTML diff | Rejected as a dependency: version 0.11.0 requires `ocrd`, which pulls in FastAPI, Docker and a database client, far too much to hash-pin for one metric. Borrowed: the side-by-side report shape, for the review sheet |
| jiwer | Small WER and CER library, wheels, needs only `click` and `rapidfuzz` | Rejected for now: it gives an edit distance and nothing our scorer lacks, and it does not know our LaTeX glyph rule |
| rapidfuzz | Fast edit distance in C, wheels, no required dependencies; 3.14.6 was uploaded 2026-08-30 | Kept in reserve: the scorer's pure-Python alignment is fast enough per page; adopt rapidfuzz only if chapter-sized alignments are slow |
| CDM, Character Detection Matching (Wang et al., 2024) | Equation metric that renders both LaTeX strings to images and matches characters spatially | Rejected: needs a full LaTeX install and a rendering pipeline, and its point (not punishing equivalent LaTeX spellings) is already met by comparing printed glyphs |
| Normalized-LaTeX comparison (im2markup's KaTeX normalizer, Deng et al., 2017) | Parse LaTeX, re-emit it in one canonical form, then compare tokens | Adopted in spirit through `latex_glyphs` in `tools/ocr_ab.py`, which reduces LaTeX to the glyphs it prints. KaTeX itself is a Node tool, so not used |
| pylatexenc | Pure-Python LaTeX parser, wheel, no dependencies | Possible later for the brace and structure checks; the first version needs only a brace counter |
| TEDS (Zhong et al., 2020) and `table-recognition-metric` | Tree-edit-distance similarity between two HTML tables | Rejected: it gives a similarity score, and a numeric table needs every cell exactly right, not a high score |
| GriTS (Smock et al., 2023) | Grid-based table similarity from Microsoft's table-transformer | Rejected as a dependency: not packaged (the `grits` name on PyPI is an unrelated 2017 project). Borrowed: compare cells by their grid position, not as a flat string |
| SSIM and image-diff tools (scikit-image) | Perceptual image similarity | Rejected: needs SciPy, and a crop must equal its page region exactly, which plain NumPy tests more strictly |
| camelot, pdfplumber, Tabula | Table extraction from PDFs | Rejected: they read a text layer, and this scan has none |
| Line and dot detection (Hough transform in OpenCV or scikit-image) | Standard way to find lines and circles in an image | Rejected as a dependency: OpenCV is a large binary and the sketches are axis-aligned, so row and column ink profiles plus a morphological opening in NumPy do the job in one 500-line script |

## Phased plan

Each phase ends with something that runs and fails on a broken input. The order follows the
Done when of SE-5: a broken diagram, table, equation and prose page must each make the command
exit non-zero, and the verified ones must pass.

1. **Diagrams and crops: done in this change.** `tools/measure.py` measures the six models and
   checks them, and checks that both crops are exact page regions. Proof below.
2. **Prose: done, see [Proof for phase 2](#proof-for-phase-2).** Page markers in the master; a
   committed RapidOCR reading per page; the two-reading
   check, the blind judge and the ledger. The five reference pages are the verified fixtures,
   and copies with one changed character, one dropped line and one "corrected" typo are the
   broken fixtures. Phase 2 reports two numbers on them: how many disagreements the judge
   settled the way the hand-checked reference reads, and how many reached a person per page.
   The judge is dropped if it ever confirms a planted error or sides against the reference.
   Person review then becomes the settler, sized in this doc, and SE-4 plans for it.
3. **Equations and tables: done, see [Proof for phase 3](#proof-for-phase-3).** The tag,
   cross-reference and repeated-equation checks; the second equation-band reading; the
   RapidOCR row-by-row number check. Fixtures: p. 38 for equations (with the subscript swap
   as the broken copy) and TABLE 4.4 for tables (32 numbers; one changed digit as the broken
   copy).
4. **One command: done, see [Proof for phase 4](#proof-for-phase-4).** `tools/validate.py`
   runs every check over `thesis/`, `figures/` and `elements/`, with the fixtures as its own
   tests. That meets SE-5's Done when. It needs the scan, so it is not a gate hook: every
   chapter PR runs it, and the gate runs its self-test.
5. **The rest of the shapes, before their chapters.** Separator shapes (before Chapter II,
   which holds "2,6.1"); crop-edge clipping and caption checks (before Chapter III's figures);
   headings against the table of contents; the FORTRAN checks (before
   Appendix D; see [Proof for the program listing](#proof-for-the-program-listing)).

SE-4 can start a chapter once phases 2 to 4 exist; phase 5's parts land before the first
chapter that needs each one.

## Proof for phase 1

`python tools/measure.py --check` on `main`'s six models: 226 values checked, all pass, exit 0.
Run on 2026-11-29 with the pinned PyMuPDF 1.28.2 and with PyMuPDF 1.27.2; both render the crops
pixel for pixel.

The fail-closed guards (a missing or extra open circle, a figure with no `CROPS` entry, a crop
that is not its page region, a verified model with no measurement, a missing model file, and
the exit code in both output formats) are also pinned by a self-test on synthetic inputs that
needs no scan: `python tools/measure.py --self-test`, which every run does first. It also has
two cases for circle matching: a model circle on a scan circle must pass, and two model
circles cannot both claim one scan circle. Each guard was disabled in turn in a scratch copy,
as were the one-to-one removal and the circle lookup, and each time the self-test failed.

Broken copies, each made in a scratch folder and checked with `--elements`, never committed:

| Change to one model | Exit | What it reported |
|---|---|---|
| FIG. 3.4(a) (210) at the first estimate's height, 2.0 instead of 3.05 (issue 8) | 1 | The top line is at 3.059 in the scan |
| (210)'s B2 dimension over the whole height (issue 9) | 1 | The lower B2 tick is at 1.503, not 0 |
| FIG. 3.4(b) without its axis sign (issue 12) | 1 | The scan has an axis sign the model lacks |
| A dashed coupling line recorded as solid | 1 | The style differs |
| TABLE 4.4's lower band line moved 5.25 to 5.4 | 1 | The line is at 5.261 |
| An extra node at (4, 5.25) | 1 | 12 nodes in the model, 11 in the scan |
| The (100,101/2) top edge moved 4.05 to 4.15 | 1 | The top is at 4.090 |
| A field the script does not measure (`loads`) added | 1 | The field is not measured |
| A new model marked verified with no measurement | 1 | No measurement for it |
| A crop 60 rows short | 1 | The crop is not the page region it claims |
| The (100,101/2) open circle dropped from the model | 1 | The scan has an open circle the model lacks |
| The height-2.0 copy, checked with `--check --json` | 1 | The JSON says `"clean": false` and lists 3 failures |
| A PNG in `figures/` with no entry in `CROPS` | 1 | Nothing checks that crop against the scan |
| The upper band line moved 6.6 to 6.65, one rounding step | 0 | Below the check's resolution on this sketch (see Limits) |

## Proof for phase 2

`tools/validate_prose.py` is the prose check. It needs only the standard library to check;
making the RapidOCR reading (`read`) and the judge's crops (`crops`) needs the wheels in
`tools/requirements-ocr-ab.txt`, unchanged, so no package was added.

```sh
python tools/validate_prose.py check thesis/02-x.md --section "Chapter II"   # exit 1 on a FAIL
python tools/validate_prose.py fixtures                                      # this section's tables
python tools/validate_prose.py --self-test                                   # every run does it first
```

For a chapter file, the second reading lives in `thesis/readings/rapidocr/pNNN.json`, the
judge's readings in `thesis/readings/judge.json` and the ledger in `thesis/ledger/<file>.json`.
For the five reference pages they are in [`tests/prose/`](../../../tests/prose/):

- `rapidocr/pNNN.json`: RapidOCR 3.10.0, the SE-2 settings, with every line's and word's box at
  300 DPI and the boxes it dropped. A second `read` reproduced all five files byte for byte.
  Where a small mark on its own row chains two printed rows into one line, `read` keeps the
  upper row first (`row_order()`); it changes none of the five files. Two pieces at the
  line's left margin, one under the other and neither a speck, mark the two rows (the lower
  one taller than 0.6 of the line, so a small subscript read alone is not one, though a
  taller one under the line's first piece still is), and each other piece goes to the nearer one, so a caption's lower row no longer lands inside its upper
  row. A stack that opens a line, such as `N/D = x`, looks the same, so its `= x` reads
  after `N`. In the pages read so far that happens only in table headings, which the prose
  check leaves out.
- `judge.json`: the blind judge's reading of each crop, keyed by the crop's hash, with the
  model and the SHA-256 of [the judge prompt](judge-prompt.md).
- `ledger.json`: 26 settled disagreements and one kept typo, "2,6.1" on p. 28.
- `plants.json`: the planted errors, as find-and-replace edits to copies of the reference
  pages. The broken copies are made in memory each run; no broken page is committed.

### How the check works

Both texts are reduced to the characters they print, by `tools/ocr_ab.py`'s rule (the
self-test holds the two to the same output on all five pages). Displayed equations are left
to phase 3; inline maths, words and punctuation count. The master and the reading are aligned
by edit distance. Each run of disagreeing characters is widened to the whole words around it,
on both sides (an inline formula is one word), and is one FAIL line, typed `changed`,
`missing` (the reading has text the master lacks), `extra` (the master has text the reading
lacks) or `line` (a reading line of 20 or more characters that is mostly not in the master).
A page whose prose character counts differ by more than 10% also fails (`count`).

The judge reads the crop of each window's reading words, cut from the 300 DPI page and named
by a hash of the page and box. It ran as fresh Opus subagents, each given one folder of
crops, the fixed prompt, and an instruction to open nothing else; real and planted crops were
shuffled together into four batches, so no batch could tell them apart. `settle` writes a
ledger entry only when the judge's reading equals the master's exactly; anything else goes
to a person.

### Results on the five reference pages

The reference pages are the master here, so every disagreement is RapidOCR's.

| Page | Disagreements | Judge read it as the reference | Sided with RapidOCR | Split | To a person |
|---|---|---|---|---|---|
| p. 2 | 4 | 4 | 0 | 0 | 0 |
| p. 8 | 6 | 6 | 0 | 0 | 0 |
| p. 10 | 4 | 4 | 0 | 0 | 0 |
| p. 28 | 8 | 8 | 0 | 0 | 0 |
| p. 38 | 4 | 4 | 0 | 0 | 0 |
| **All** | **26** | **26** | **0** | **0** | **0** |

26 disagreements over five pages, 5.2 a page, against the 7 a page this design expected from
SE-2's count; all 26 went into the ledger on the judge's word, and none reached a person. The
judge also read the p. 28 heading as "2,6.1", the typo all three SE-2 engines "corrected".

One earlier run had a 27th window: a superscript 1 in Eq. (2.17) that RapidOCR set on a line
of its own, which the check took for prose. The judge read "1", which is what is printed, but
against the reference's prose that counted as siding with RapidOCR. It was the check's error,
not the judge's. A reading line is now absorbed into a displayed equation as one of its
scripts only when all five hold: it has at most 3 characters, it is not a connecting word
("and", "or", "for" and the like), it is not a list marker ("(1)" or "(a)"), it lies inside the horizontal span of an equation line,
and it is within half a line height of a line that aligns with the equation itself, never of
another absorbed line. On the reference pages that absorbs exactly the one superscript. A first
version of the rule tested only the vertical distance; it also absorbed the "and" between
Eqs. (2.30b) and (2.30c) on p. 28, so dropping that word went unflagged (plant L3 below, which
the first version missed). The data behind 3 characters: the only script line RapidOCR split
off on these pages is "1"; a script in this thesis is at most a sign and two digits ("-1",
"22"), and every prose line is longer.

The list marker came later (SE-27). A marker also never counts as part of the equation itself: a
"(1)" that the master dropped can align with the end of a tag such as (2.1), and used to pass that
way. No chapter page changed with the rule: none has a script in round brackets on a line of its own.

### The planted errors

Each plant is one edit to a copy of one reference page. Run with the ledger above, so a plant
must show up as a new FAIL.

| Plant | Page | What was planted | Flagged | Judge read | Verdict |
|---|---|---|---|---|---|
| S1 | 2 | "highrise" as "highrlse" | yes, `changed` | highrise | sides with the scan |
| S2 | 10 | "12 storeys" as "13 storeys" | yes, `changed` | 12 | sides with the scan |
| S3 | 2 | "i.e.," as "i.e.;" | yes, `changed` | i.e., | sides with the scan |
| S4 | 8 | "SAP4 [24]" as "[21]" | yes, `changed` | [24] | sides with the scan |
| S5 | 10 | "investigated" as "investigted" | yes, `missing` | investigated | sides with the scan |
| L1 | 2 | A dropped line, "in the representation of the mass. In some cases, crude" | yes, `line` | refinement / in the representation of the mass. In some cases, crude | sides with the scan |
| L2 | 8 | A repeated line | yes, `extra` | obtain / further | sides with the scan |
| L3 | 28 | The connecting "and" between Eqs. (2.30b) and (2.30c) dropped | yes, `changed` | and / $\{\bar{X}_1\} = [T_0]^T\{X_0\}$ (2.30c) | split, to a person |
| L4 | 38 | The connecting "and" between Eqs. (2.16) and (2.17) dropped | yes, `missing` | and | sides with the scan |
| I1 | 38 | Invented text, "two new algorithms" | yes, `extra` | two algorithms | sides with the scan |
| T1 | 28 | "Corrected" typo, "2,6.1" as "2.6.1" | yes, `kept` | not asked | the kept-typo guard needs no reading |
| T2 | 8 | "Corrected" capital, "Chapters" as "chapters" | yes, `changed` | Chapters | sides with the scan |
| T3 | 38 | "Corrected" punctuation, the comma in `"block elimination", and` dropped | yes, `missing` | elimination", | sides with the scan |
| M1 | 28 | Swapped script letters in inline maths, $m^{th}$ as $m^{ht}$ | yes, `changed` | $m^{th}$ level | split, to a person |
| M2 | 38 | A wrong subscript in inline maths, $[K_{22}]$ as $[K_{12}]$ | yes, `changed` | $[K_{22}]$ | sides with the scan |

All 15 flagged. The judge was asked about 14 and confirmed none: 12 times it read what the
scan prints, and twice its reading matched neither side exactly, so it went to a person. In
M1 RapidOCR had a speck comma there; in L3 the window ran into the displayed equation, which
RapidOCR reads without its overbar. T1 is caught only because the ledger keeps "2,6.1":
RapidOCR reads "2.6.1" too, so two readings cannot see that correction.

No reference page has an inline formula with two different subscripts, so M1 swaps the letters
of a superscript and M2 changes a subscript; a true swap of two subscripts lands in a
displayed equation, which phase 3 checks.

**The settler's error rate, on these fixtures: 0 of 26** real disagreements settled against
the reference, and **0 of 14** planted errors confirmed (0 of 15 since X2 joined them). The judge stays the default settler.
One plant is printed as a known limit, not counted, and not flagged:

| Plant | What was planted | Why the check cannot see it |
|---|---|---|
| X1 | $[K_{22}]$ as $[K^{22}]$ | The glyph rule counts a subscript and a superscript as the same characters, and RapidOCR's output cannot tell them apart either |

X2, "large-" / "panel" at a line end joined as "largepanel", was a limit too until SE-26. A
hyphen that ends a line is free to drop only when nothing shows it belongs. If the chapter's own
readings print the same two words with a hyphen inside a line, as "large-panel" is on p. 8, the
hyphen is part of a compound and must stay. With that rule taken out, X2 is not flagged and
`fixtures` exits 1.

`fixtures` exits 1 if a `flag` plant is not flagged, if the judge confirms one, if a crop it
needs has no judge reading, or if the clean reference pages fail.

### The self-test

`python tools/validate_prose.py --self-test` runs its guards on synthetic pages with no scan:
a malformed marker, an unclosed comment, text before the first marker, a page marked twice or
out of order, a missing or extra page, a page with no reading, the count band, a skipped line,
a malformed settled or kept ledger entry, a ledger entry settling its pinned window (and an
edit in its context reopening it), a kept typo changed, the judge settling only on an exact
match, an agent's entry whose crop the judge has not read, the exit code, a compound's hyphen
kept at a line end while a broken word's stays free, and the conditions on a script line next to
an equation (a connecting word, a list marker, a line outside the equation's span, a full prose
line, and a short line that
is close only to another absorbed line must each stay prose and fail when the master drops it;
a real stray superscript must still be absorbed). It also checks that a
changed displayed equation does not fail the prose check, that a line-end hyphen is free, and
that the glyphs match `tools/ocr_ab.py`'s on all five reference pages. Each guard was disabled
in turn in a scratch copy and each time the self-test failed (20 of 20 at first; the four guards
of SE-26 and SE-27 the same way).

## Proof for phase 3

Two tools, both standard library to check, with the same shape as the prose check: FAIL
lines, a ledger, a blind judge, a self-test, and planted errors applied in memory. Cutting
crops (`crops`) and reading a table (`read`) need the wheels in `tools/requirements-ocr-ab.txt`,
unchanged, so no package was added.

```sh
python tools/validate_equations.py check thesis/02-x.md --section "Chapter II"  # exit 1 on a FAIL
python tools/validate_equations.py fixtures
python tools/validate_tables.py check thesis/04-x.md --table 4.4 --crop table-4-4
python tools/validate_tables.py fixtures
python tools/validate_tables.py crops OUT thesis/04-x.md --table 4.4 --crop table-4-4   # judge crops
python tools/validate_tables.py settle thesis/04-x.md --table 4.4 --crop table-4-4      # judge -> ledger
```

`check`, `crops` and `settle` take the chapter file and read the files named by `--readings`,
`--ledger` and `--judge` that they use (`check` the readings and ledger, `crops` the readings
and judge file, `settle` all three); given no file, they read the fixture. `judge-merge` writes
the judge file named, and `merge` the second or judge file its `--as` names; both print that
path relative to the repo inside it and as given outside it.

The fixtures are in [`tests/equations/`](../../../tests/equations/) and
[`tests/tables/`](../../../tests/tables/):

- `tests/equations/p020.md`: the three displayed equations of printed p. 20, transcribed from
  the scan for this fixture. Eq. (2.17) first appears there, and p. 38 restates Eqs. (2.16)
  and (2.17), so the restatement check needs it. The other fixture pages are the five
  reference pages. The fixture is checked as two chapter files, as the thesis will be: pp. 2
  to 28 (Chapters I and II) and p. 38 (Chapter III), so p. 38's restatements are compared
  across files, through the index.
- `tests/equations/rapidocr/p020.json`: the RapidOCR reading of p. 20, made by
  `validate_prose.py read`, the same settings as phase 2's. It and phase 2's readings locate
  each formula on its page.
- `tests/equations/readings.json` and `judge.json`: the blind second reading and the judge's
  third reading of each formula crop, keyed by the crop's hash, with the model and the SHA-256
  of [the equation prompt](equation-prompt.md).
- `tests/tables/rapidocr/table-4-4.json`: RapidOCR 3.10.0 on `figures/table-4-4.png`, every
  segment with its box. A second `read` reproduced it and `p020.json` byte for byte.
  `tests/tables/judge.json`: the judge's readings, by phase 2's [judge prompt](judge-prompt.md).
- `ledger.json` and `plants.json` in each folder.

### How the equation check works

Every displayed equation and every inline formula is cut out of the 300 DPI page (for the ones with
no script, added later, see [the proof](#proof-for-inline-formulas-with-no-script)). Where it is comes from the page's RapidOCR reading, aligned with the
master by the prose check's own alignment: an equation is the reading lines that align mostly
with it, plus the line where RapidOCR read its number at the right margin, plus any script
line the prose check already gives it; an inline formula is the reading words its glyphs align
with. The number anchors the equation. Without it, plant E8 (a dropped minus in the
matrix of Eq. (2.15)) tipped a half-misread line below the 50% mark, and the equation could not
be found. A formula the check cannot find fails (`locate`), never passes.

RapidOCR's full-page read can skip a formula line, or read it in part (`T` for T to the -1).
The formula then fails as `locate`, and the fix is a better reading, never a skip.
`validate_prose.py read --band PAGE:X0,Y0,X1,Y1` also reads that region on its own and adds
the words that meet nothing the full-page read has. `--reread` takes the same box, but its
reading replaces the page segments whose middle lies in the box, for a line that was read in
part. A reread that does not cover both ends of every word it replaces fails, so it cannot take
a word out of the reading, and so do a reread that replaces nothing and a page or a band that
reads as nothing. The reading file records both kinds of box, and lists what a reread
replaced under `dropped`.

A fresh Opus context read each crop alone with the equation prompt, as LaTeX; a second fresh
context, the judge, read the same crops with the same prompt. Neither saw the master or the
other reading. `eq_tokens` reduces both LaTeX strings to the glyphs they print, each tagged
with its script position (baseline, subscript, superscript, a script's script), with accents
kept on their letter and layout dropped (`\left`, `\begin{aligned}`, `&`, `\\` with a length
such as `[4pt]`, braces),
and with a subscript and superscript on one letter put in one order, since they print stacked.
So `[K_{22}]` and `[K^{22}]` differ, `^T` and `^{\mathrm{T}}` do not, and `\bar` equals
`\overline`. The two token lists and the two equation numbers must be equal. A disagreement
reads:

```
FAIL fixture pages p. 38 [display (2.17)] master "+[K_{12}][K" vs second reading "+[K_{21}][K"
```

Checks on the master alone: braces balance and no `$` is left open (`brace`); no matrix row
starts with a bare `[`, which LaTeX can take as the length after `\\` and not print, so it is
written `\\ {[K_{21}]}` (`row`); a new equation
number is the next one, (2.30a) after (2.29) and (2.30b) after (2.30a), with gaps checked only
where the file holds every page between, and a chapter whose first page the file holds starts
at (n.1) (`tag`); a number seen before, or one in another chapter's numbering, is a
restatement and must print the same tokens as its first appearance (`restated`), found
earlier in the same file or, through a thesis-wide index of the equations each other chapter
file defines in its own numbering, in another file. A `kept` entry for that page and tag may pin
one differing piece as printed, and each pin excuses one occurrence on that page and tag. The
pin is LaTeX that prints the piece or, for a piece cut inside a fraction, such as `}n^{2}`, the
piece as the FAIL line shows it. A
restatement no file defines fails (`tag`). Every "Eq. (n)" in the prose names an equation the
thesis has, or a group of lettered equations (na), (nb) when no unlettered (n) exists
(`reference`). One check reads the scan
without a vision model: RapidOCR's numbers at the right margin, top to bottom, must be the
master's on that page (`ocr-tag`). Its first run flagged p. 20: "Eq. (2.15)." ends two prose
lines at the right margin. A number right after "Eq.", "Eqs.", "and", "or" or "to" is now a
cross-reference, not an equation number.

The ledger keeps the last term of Eq. (2.17), $[K_{21}] \ldots [K_{12}]$, on both p. 20 and
p. 38 as `kept` entries, so a later "correction" fails even if both readings missed it. A
ledger entry, settled or kept, on a page no checked file holds (p. 83 typed for p. 38)
settles and keeps nothing, so it fails as `ledger` instead of going unseen; the fixture's one
ledger is shared by its two files, and each file leaves the other's pages to it.

### How the table check works

The master table is a caption paragraph starting "TABLE n.n" and the first pipe table after
it, its header one cell per printed column, the words of a spanning heading repeated in each
column it spans (the shape TABLE 4.4 already has in the conversion sample). The RapidOCR
reading is grouped by position, never by text: number columns are clusters of x-centres that
have a number in at least half the rows the master's sparsest number column fills (so the "1"
and "7" specks among the element sketches do not make a column, while TABLE 4.2's mode
column, one number per group of six rows, does); printed rows are clusters by y with two or more cells, paired with
master rows in order; a one-cell row is a stray the master must answer for. A column the
master fills in under half its rows (TABLE 4.2's mode numbers, printed once per group,
between its rows) does not group the rows: the other number columns do, and each of its
values joins the last row starting above it, with a quarter line of slack. A segment wholly
inside a `SKETCH_REGIONS` box is left out here too (TABLE 4.2's node-numbering key). Where the
master's first column numbers every row (TABLE 3.4), a printed row must also have a cell in
that column, and a row lying wholly above the first printed row is left to the header check,
so digits printed over the headings ("ND = 2") and specks above the box are header text, not
rows. On the master side, a number column's body cells are all numbers or blank, with at
least one number, and a blank cell is compared as blank; when the first column is a number
column, the cell check compares it and no element label is checked. Every cell must
equal the master's exactly, sign and decimal mark included. Each column's header text, top to
bottom, must equal the master's header cell; the caption and each group's element label are
compared by the characters they print. A disagreement names the row and column by number, so
renaming a header does not reopen settled cells.

Three shapes in Chapter V need more. Where the first column is a label that prints as a number,
one to a row (`10^7`, `1 (1)*`, `10-11` in TABLES 5.1, 5.2 and 5.6), its cluster of x-centres
is left out of the number columns, and each row's label is what the reading has beside that
row, a footnote mark `*` included. Where digits in the header bridge two columns (TABLE 5.3's `n = 7` over CASE 1 and CASE
2), so the clusters do not match the master's columns, they are taken again from the last lines
with two or more numbers, as many as the master has rows; everything above those is header.
Where the columns print on alternate half-lines, so no row of the master fills two number
columns side by side (TABLES 5.4 and 5.5), a line may hold one number: every line counts from
the first with two, and one-number lines past the master's last row stay strays.

A table with no number column (TABLES 3.1, 3.2, 3.3 and 3.5) is checked by its words instead
(SE-55). The caption is compared as above. Then the master's words, its header with a
spanning heading counted once (the words a header cell opens with that also open the cell
left of it, whether the heading is the whole cell or sits over sub-headings) and every body
cell, an image link printing nothing, are
compared with the words RapidOCR read below the caption, both ways, as multisets: a word the
master has and the reading lacks fails, and so does a word the reading has and the master
lacks. Words are split at spaces and compared by the characters they print. A segment lying
wholly inside a box listed for its crop in `SKETCH_REGIONS` (in `validate_tables.py`, in the
reading's own pixels) is left out, so specks inside an element sketch do not fail the check;
a speck outside every box must be settled like any other word. Each segment with a word
either way becomes one item, offered to the judge as the master would print that segment: an
extra word is swapped for the missing word most like it, if the two share at least half
their characters, and dropped otherwise, so a speck is offered as nothing. A missing word no
segment answers for is an item with no crop. Items settle through the ledger by their pin,
as cells do. Where a word sits is not checked.

A table printed sideways is read upright: `read <crop> --rotate 90` turns the crop clockwise
by 90, 180 or 270 degrees before RapidOCR reads it, and stores the turn in the reading, so
judge crops are cut from the same upright image. The crop PNG stays as printed.

Where RapidOCR runs narrow columns together (TABLE 4.1 read "34.0|34.0|34.062.0" as one
segment), `read <crop> --cuts TOP:X1,X2,...` reads the band above TOP whole and the part
below it in strips cut at the xs, each padded with white, and puts every box back in the
crop's frame. The cuts are stored in the reading, so a re-read can repeat them.

A table continued on another page prints a caption of its own there, `TABLE 4.6
(continued)`, over the rest of its rows. The master writes that caption as printed, then the
continued rows as a pipe table with the same header. That part is checked as a table of its
own, keyed `4.6 (continued)`, against its own crop `table-4-6-continued`, with its own
reading; only a caption that is exactly `TABLE n.n (continued)` is one. The lists of tables
name only the first part, so the continued caption is not a list entry.

Chapter V prints one caption as `Table 5.3  FORCES ...`, not `TABLE 5.3`, and a prose
paragraph that opens with "Table 5.2 shows". A mixed-case line is a caption only with two
spaces after the number, as the master writes it; with one space it is prose.

### Results on the real pages

Equations, as phase 3 measured them (the [formulas with no script](#proof-for-inline-formulas-with-no-script) later added three). 13 formulas on the fixture pages: 10 displayed equations (pp. 20, 28 and 38) and 3
inline formulas with scripts (two $m^{\underline{th}}$ on p. 28, $[K_{22}]$ on p. 38).

| Page | Formulas | Second reading agrees with the master | Judge reads it as the master |
|---|---|---|---|
| p. 20 | (2.15), (2.16), (2.17) | 3 | 3 |
| p. 28 | (2.29), (2.30a), (2.30b), (2.30c), $m^{\underline{th}}$ twice | 6 | 6 |
| p. 38 | (2.16), (2.17), (3.2), $[K_{22}]$ | 4 | 4 |
| **All** | **13** | **13** | **13** |

No disagreements, so the ledger settles none. The tag, restatement, reference and `ocr-tag`
checks pass on all six pages. The second reading and the judge wrote the same 13 strings,
except that the judge left out the `&` alignment marks in Eq. (2.29), which print nothing.

TABLE 4.4. 50 comparisons: the caption, 6 header cells, 41 cells (40 printed numbers and one
stray) and 2 labels. RapidOCR disagreed on 9, and the judge read all 9 as the master has them:

| Part | Master | RapidOCR | Judge |
|---|---|---|---|
| Caption | TABLE 4.4 | TABLE 4 (a speck over the second 4) | TABLE 4.4 |
| Header, column 1 | Panel Element Type | Panel Element Type 1 (a speck) | Panel Element / Type |
| Header, column 3 | Consistent Mass ε_F | Consistent Mass EE | Consistent Mass / ε_F |
| Header, column 5 | Lumped Mass CASE A ε_F | Lumped Mass CASE A (ε_F not read) | Lumped Mass / CASE A / ε_F |
| Row 1, column 6 | 0.007 | 0.007. | 0.007 |
| Row 4, Mode | 4 | nothing (a blot beside it) | 4 |
| Row 4, column 4 | 0.020 | .0.020 | 0.020 |
| Row 4, column 6 | 0.126 | : 0.126 | 0.126 |
| Below row 8, column 6 | nothing | 0 (a pen mark under the border) | nothing |

All 9 went into the ledger on the judge's word, none to a person. Every one of the 32 numbers
of the table and the 8 mode numbers agree once the specks are settled, as SE-1 found by hand.

### The planted errors

Equations (`tests/equations/plants.json`), each one edit to a copy of the fixture pages:

| Plant | Page | What was planted | Flagged by | Judge read | Verdict |
|---|---|---|---|---|---|
| E1 | 38 | Eq. (2.17)'s last term swapped to $[K_{12}] \ldots [K_{21}]$ (SE-1 issue 4) | display, restated, kept | $[K_{21}] \ldots [K_{12}]$ | sides with the scan |
| E2 | 38 | A dropped tilde, $[\tilde{L}][L]^T$ (SE-1 issue 5) | display | $[\tilde{L}][\tilde{L}]^T$ | sides with the scan |
| E3 | 38 | A dropped overbar, $[K]$ for $[\bar{K}]$ in Eq. (2.16) | display, restated | $[\bar{K}]$ | sides with the scan |
| E4 | 38 | A subscript set as a superscript, $[K^{22}]$ in Eq. (3.2) | display | $[K_{22}]$ | sides with the scan |
| E5 | 38 | A wrong number, (3.2) as (3.3) | display, ocr-tag | (3.2) | sides with the scan |
| E6 | 38 | A lost inverse in Eq. (2.16) | display, restated | $[K_{22}]^{-1}$ | sides with the scan |
| E7 | 28 | A lost transpose in Eq. (2.30b) | display | $[T_0]^T$ | sides with the scan |
| E8 | 20 | A lost minus in the matrix of Eq. (2.15) | display, row | $-[K_{22}]^{-1}$ | sides with the scan |
| E9 | 28 | A dropped overbar in Eq. (2.30a) | display | $[\bar{K}_1]$ | sides with the scan |
| E10 | 28 | A wrong subscript, $\{X_1\}$ for $\{X_0\}$ in Eq. (2.29) | display | $\{X_0\}$ | sides with the scan |
| R1 | 20 | The first appearance of Eq. (2.16) changed, which p. 38 restates | display, restated | as printed | sides with the scan |
| C1 | 38 | "Eqs.(2.16) and (2.18)", a reference to no equation | reference | not asked | the check reads no crop |
| I1 | 38 | Inline $[K_{22}]$ as $[K^{22}]$ (phase 2's limit X1) | inline | $[K_{22}]$ | sides with the scan |
| I2 | 28 | Inline $m^{\underline{th}}$ as $m_{\underline{th}}$ | inline | $m^{\underline{th}}$ | sides with the scan |
| B1 | 28 | A row of Eq. (2.29) that starts with a bare `[` (added by SE-57) | row | not asked | the check reads no crop |
| I3 | 28 | A bar added to inline $[K]$, which has no script (added later) | inline | $[K]$ | sides with the scan |

TABLE 4.4 (`tests/tables/plants.json`), each one edit inside the table on a copy of
`docs/conversion-sample.md`:

| Plant | What was planted | Flagged | Judge read | Verdict |
|---|---|---|---|---|
| D1 | One changed digit, 0.239 as 0.229 | row 3, column 6 | 0.239 | sides with the scan |
| D2 | A lost minus, -2.7 as 2.7 | row 8, column 3 | -2.7 | sides with the scan |
| D3 | A moved decimal mark, 35.2 as 3.52 | row 6, column 5 | 35.2 | sides with the scan |
| M1 | A moved cell in a row: mode 2's two ε_S values swapped | two cells | 0.003, 0.018 | sides with the scan |
| M2 | A moved cell across rows: 21.7 and 38.3 swapped | two cells | 21.7, 38.3 | sides with the scan |
| H1 | "Lumped Mass CASE A" as "Lumped Mass (Case A)" (SE-1 issue 14) | header columns 5 and 6 | Lumped Mass / CASE A / ε_F, and ε_S | the scan; split on one, since RapidOCR missed ε_F |
| H2 | The two header groups swapped over the columns | header columns 3 to 6 | each column's printed heading | the scan, or split |
| C1 | The caption's hyphen as an em dash (SE-1 issue 15) | caption | REF. [41] - CANTILEVER ... | split, to a person |
| L1 | A wrong element label, (3,100,110,110/1,2,1) | label, group 2 | (3,100,110, / 110/1,2,2) | sides with the scan |

As first measured, before I3: all 24 flagged, and the judge confirmed none. It was asked about 22 plants (equation plants C1
and B1 need no reading). On 19, every crop it read matched the scan's side exactly. On 3 (H1, H2
and the table's C1) at least one crop matched neither side exactly, so the check sends those
to a person: in each the judge read the scan correctly, but the scan's side was RapidOCR's
reading, which missed ε_F or the 4.4, so the two could not match.

**The judge's error rate on these fixtures: 0 of 22** real disagreements and formulas read
against the master (13 formulas, 9 table disagreements), and **0 of 22** planted errors
confirmed. The second reading of the equations also read all 13 as printed, so it disagreed
with the master only where a plant put an error.

`fixtures` exits 1 if a plant is not flagged, if the judge confirms one or has no reading for
its crop, if the clean fixture fails, or if a real disagreement is not read as the master.

### The self-tests

`python tools/validate_equations.py --self-test` runs its guards on synthetic pages, with no
scan and no committed reading: `eq_tokens` keeping a subscript apart from a superscript, a
swap, a dropped tilde, a lost minus or transpose, a cube root from a square root, and equal for `\bar`/`\overline`, the `^T`
spellings, stacked script order and `bmatrix`/`\left[`; then a compared equation, inline
formula and number; an inline formula with no script, listed with its bar and without; unbalanced braces and an open `$`; a matrix row that starts with a bare
`[`, and a reading's bracket after `\\` kept unless it holds a length (SE-57); a changed restatement and a number in
another chapter's numbering seen nowhere before; across two chapter files, a correct
restatement that must pass, a changed one, and one no file defines; a number that falls,
skips, or does not start its chapter at (n.1), each on its own so no other tag rule covers
for it; a gap across a page the file lacks, which must pass; a malformed number; a reference
to no equation; RapidOCR's numbers differing, and a prose "Eq. (2.2)" at the right margin,
which must not count; a page with formulas and no RapidOCR reading; a formula with no second
reading; a formula it cannot find; an equation whose line RapidOCR misread, found by its
number; a missing page; a kept oddity removed; a malformed ledger entry; a settled or kept
entry on a page no checked file holds, which must fail (and pass when another file sharing
the ledger holds that page); a ledger entry settling only its pinned equation; the judge
settling only on an exact match; an agent's entry whose crop the judge has not read; the exit
code; and (SE-44) a crop of `$\sigma_y$` that
must not take in the word before it, which fails when the alignment spells the Greek out.

`python tools/validate_tables.py --self-test` checks, on a synthetic table: a changed
digit, a moved cell, a lost sign, a header, a caption, a label, a row count, a missing column,
a stray cell, no table, no reading, a malformed ledger entry, a pinned entry settling only its
cell, an agent's entry whose crop the judge has not read, the judge's exact match, and the exit
code. Then, on a synthetic table with no number
column (SE-55): its words matching, with a page number above the caption and a speck inside
its sketch box, must pass; a word changed, dropped or added, and a speck outside the box or
on its edge, must fail; misread words are offered to the judge as the master prints them, a
speck as nothing, and settle through the ledger; a missing word no segment answers for is
one item with its count; one extra word is one item; and a master word answers for one
misread only; a spanning heading over sub-headings prints its words once. SE-44 adds
TABLE 4.2's shape, a mode number printed once per group of three rows with a sketch key to
the right, which must pass, also with a mode number typed a little above its row; a stray
mode number above the first row, which must fail as a cell and not crash; `--cuts` strips,
boxes and parsing; and a continued part found apart from the first. Chapter V adds three
shapes, each passing as printed and failing with planted errors: labels that print as numbers
(`number-labels`), header digits that bridge two columns (`header-digits`) and columns printed
on alternate half-lines (`half-lines`). Last, `--rotate` turns a crop clockwise and takes only 0, 90, 180 or 270, and a judge crop cut from a turned reading gets its own id, while an unturned one keeps its old id. SE-58: `crops`, `settle` and `judge-merge` act on a
chapter file and paths outside the repo (a planted wrong cell writes its crop and its ledger
entry; `judge-merge --judge` outside the repo exits 0), and `validate_equations.py merge`
prints an outside path the same way.

`python tools/validate_tables.py sideways` needs the RapidOCR wheels, so it is not in the
self-test. It draws a small text-only table, turns it sideways, and runs `read` on it: with
`--rotate 90` it must pass and the stored size must be the upright one; with `--rotate 0` it
must fail; and a judge crop of one word, cut from the upright image, must read as that word.

Each guard was disabled in turn in a scratch copy (an `if` made false, a loop given nothing,
a statement removed) and each time the self-test failed: 25 of 25 and, for the phase 3 table
guards, 14 of 14. The same run
on `validate_prose.py`, whose alignment phase 3 reuses through a new `page_alignment()`,
still catches 20 of 20, and its fixtures still pass.

SE-55's word check and `--rotate` were hand-mutated the same way: 72 mutations of its
changed lines, all caught by the self-test or by `sideways`. SE-58's 17 mutations of the path
printing and the `file` argument in both tools were all caught by the self-test.

## Proof for phase 4

`tools/validate.py` is the one command. It adds no package: the text checks need only the
standard library, and the diagram and crop check needs the scan and the wheels in
`tools/requirements.txt`, as `measure.py` always has.

```sh
python tools/validate.py                  # the whole tree: exit 1 on any FAIL, 2 without the scan
python tools/validate.py --complete       # also FAIL a chapter not written yet, or legacy
python tools/validate.py fixtures         # SE-5's Done when, the table below
python tools/validate.py fixtures --only prose:S2   # one case, exiting with its own code
python tools/validate.py --self-test      # every run does it first; needs no scan
```

### What it checks

**Coverage.** The chapter files are the ones in `ROADMAP.md`'s table (the row
`09…12-appendix-a–d.md` stands for four files), paired in order with the 13 sections of
`source/page-map.json`. Each row's first and last printed page must be its sections' first and
last, and each file's number must be its place in the list, or the run fails. A chapter file
must hold every page of its section, the cover and dividers too, checked by the prose check's
page markers; a page map entry of a kind no marker rule covers fails.

Then, for every chapter file that exists:

| Check | What it runs | Fails closed on |
|---|---|---|
| Prose | `validate_prose.py`'s check against `thesis/readings/rapidocr/pNNN.json`, with tables and figures left out ([SE-30](#proof-for-se-30-tables-and-figures-in-the-prose-check)) | no page markers, a page missing or extra, a page with no reading, no ledger `thesis/ledger/<file>.json`, a table or figure with no crop on its page |
| Equations | `validate_equations.py`'s check, every time, so a cross-reference is checked even in a file with no formula; the index of equations is built from every other checked chapter file | a file with a formula but no `thesis/readings/equations.json` or no ledger `thesis/ledger/<file>.equations.json` |
| Tables | `validate_tables.py`'s check for each "TABLE n.n" caption, against `thesis/readings/tables/table-n-n.json` | no crop `figures/table-n-n.png`, no reading, no ledger `thesis/ledger/<file>.tables.json`, a caption used twice, a pipe table no caption claims |
| Program listing | `validate_listing.py`'s check on the two code blocks of each page of kind `rotated_listing`, named by their half pages (```` ```fortran 265L ````, then ```` ```fortran 265R ````), and on the one block of each page marked `printout` (```` ```text 258 ````), against `thesis/readings/listing/265L.txt` and the like; every other check sees those blocks blank | a block missing or out of order, no reading, no ledger `thesis/ledger/<file>.listing.json`, anything else on a `rotated_listing` page |
| Content | nothing reads it yet | any other code block, raw HTML, an image link to a file not under `figures/` or `elements/` |
| Lists of tables and figures | each entry's number and page against the page map, the crops in `tools/measure.py` `CROPS` and every checked file's captions ([SE-32](#proof-for-se-32-the-lists-of-tables-and-figures)) | a page that is not printed, a page outside the section the number names, a page other than the crop's or caption's, no caption in a checked chapter, a list outside the front matter; an entry whose chapter is not written yet is a NOTE, and a FAIL under `--complete` |

Raw HTML has the shapes of [CommonMark 0.31 §6.6](https://spec.commonmark.org/0.31.2/#raw-html)
and [§4.6](https://spec.commonmark.org/0.31.2/#html-blocks): an open or closing tag (`<` or `</`,
an ASCII letter, then letters, digits or `-`, then whitespace, `/`, `>` or the end of the text; at
a line start neither needs a `>`), a comment `<!--`, a processing
instruction `<?`, a declaration `<!` and a letter, and CDATA. Any name counts, so `<div>`,
`<word>`, `<sub-total>` and `<canvas>` all fail. The exact page markers are the one comment
allowed. Code spans and `$...$` are left out first, each only within its block: neither
crosses a blank line, so a stray tick or dollar cannot hide a tag paragraphs away. An escaped tick or dollar, `` \` `` or
`\$`, opens neither. `x < y and
z > w` (a space after `<`) and an autolink `<https://...>` (a colon after the scheme) have none
of these shapes and pass; an autolink is prose text, which the prose check reads.

Over the tree: `measure.py`'s checks of every crop and model, the same `evaluate()` its
`--check` runs, with a committed crop that is missing now counted as not matching instead of
crashing; and any file in `thesis/`, `figures/` or `elements/` that no check reads fails. A
file under `thesis/` counts as read only when the run read it, or would have, for a chapter
file it checked, never by the shape of its name: a page reading for a page of a checked file;
its prose and equations ledgers; its tables ledger and `tables-judge.json` only when it has a
TABLE caption, and `readings/tables/table-n-n.json` only for a caption "TABLE n.n";
`equations.json` and `equations-judge.json` only when some checked file has a formula; and
`judge.json` when any file is checked. So a reading or ledger for a chapter that is pending or
legacy fails too, as does a table reading no caption names. In `figures/` every PNG must be a
`measure.py` crop, and in `elements/` every `.svg` and `.preview.png` needs its model.

The FAIL lines are the three tools' own, which already share one shape, and `measure.py`'s
turned into it: `FAIL <path> <page or nothing> [<type> <where>] <what differs>`, for example
`FAIL elements/fig-3-4-a-type-210.json [diagram horizontal line at y=2.0] model 2.000, scan
3.059`. A `measure.py` failure the mapping does not recognise is still printed as a FAIL
against `elements/`, never dropped. The command exits 1 on any FAIL, and 2 when the scan is
missing, never 0.

**A chapter not written yet** is listed as `PENDING` and does not fail, which let `main` pass
while the chapters were converted one by one. `--complete` turns each into a FAIL; the
"Faithful digitization" feature needs `python tools/validate.py --complete` to exit 0. Every
chapter is written now, so nothing is `PENDING`.

**`LEGACY`** in `tools/validate.py` held `thesis/00-front-matter.md` until it was converted: a
file listed there is pinned to the SHA-256 of its bytes and not checked, so it cannot drift while
exempt, and `--complete` fails it too. The list is empty now.

On `main` today: 13 chapter files, 13 checked, 0 legacy, 0 not written yet; 6 models (all
marked verified) and 91 crops checked against the scan; `clean`, exit 0, in
[this run](https://github.com/kphutt/super-element/actions/runs/51800272274).

### SE-5's Done when

`python tools/validate.py fixtures` runs the verified fixture of each content type and every
planted error, each through the same functions the tree check calls, and prints each case's
exit code. It exits 1 unless every verified case exits 0 and every planted error exits 1.

| Content | Verified fixture | Exit | Planted errors | Each exits |
|---|---|---|---|---|
| Diagrams and crops | the six models in `elements/` and every crop in `figures/`, against the scan | 0 | 11, in [`tests/diagrams/plants.json`](../../../tests/diagrams/plants.json): phase 1's broken copies (the (210) height, the B2 dimension, the axis sign, a dashed line drawn solid, an extra node, a dropped open circle, an unmeasured field, an unmeasured verified model, a crop 60 rows short, a PNG with no `CROPS` entry), plus plant R1 (added by SE-50): a hand-edited generated SVG, which `tools/validate.py` now catches through `measure.load_regen`, as `measure.py --check` does | 1 |
| Tables | TABLE 4.4 in `docs/conversion-sample.md` | 0 | 9, phase 3's (`tests/tables/plants.json`) | 1 |
| Equations | the reference pages and p. 20, as two chapter files | 0 | 16: phase 3's 14, SE-57's and I3 (`tests/equations/plants.json`) | 1 |
| Prose | the five reference pages | 0 | 16: phase 2's 15 and X2 (`tests/prose/plants.json`) | 1 |
| Prose, with a table or figure | pp. 68 and 97 (`prose-regions`, added by SE-30) | 0 | 6 (`tests/prose/regions/plants.json`) | 1 |
| Prose, unnumbered dividers | PDF indexes 3 and 20 (`prose-dividers`, added by SE-31) | 0 | 4 (`tests/prose/dividers/plants.json`) | 1 |
| Prose and lists, the list of tables | pp. viii and ix (`prose-lists`, added by SE-32) | 0 | 9 (`tests/prose/lists/plants.json`) | 1 |

Phase 2's two known limits, X1 and X2, exited 0 as before (X1 is caught by the equation check,
plant I1; X2 is flagged since SE-26). One case at a time, with its own exit code:

| Command | Exit | First FAIL line |
|---|---|---|
| `fixtures --only diagrams` | 0 | none |
| `fixtures --only diagrams:G1` | 1 | `FAIL elements/fig-3-4-a-type-210.json [diagram horizontal line at y=2.0] model 2.000, scan 3.059` |
| `fixtures --only tables` | 0 | none |
| `fixtures --only tables:D1` | 1 | `FAIL docs/conversion-sample.md TABLE 4.4 [cell row 3, column 6] master "0.229" vs second reading "0.239"` |
| `fixtures --only equations` | 0 | none |
| `fixtures --only equations:E1` | 1 | `FAIL fixture chapter III p. 38 [restated (2.17)] master "+[K_{12}][K" vs its first appearance on fixture chapters I-II p. 20 "+[K_{21}][K"` |
| `fixtures --only prose` | 0 | none |
| `fixtures --only prose:S2` | 1 | `FAIL reference pages p. 10 line 61 [prose changed] master "13" vs second reading "12"` |

The plants are applied in memory; no broken file is committed. Whether the judge confirms a
plant is each tool's own `fixtures` command's to test, as phases 2 and 3 report; this command
tests the verdict.

### The self-test and the gate

`python tools/validate.py --self-test` builds a synthetic tree in a temporary folder (a
five-file `ROADMAP.md`, its page map, one clean chapter file with synthetic readings and an
empty ledger, one legacy file) and must pass it clean. Then each case changes one thing and
must produce its FAIL: `ROADMAP.md` and the page map disagreeing on a first page, a last page,
or the file count; a malformed name, range or page span; a file out of number order; no
chapter table; a legacy file edited, or a legacy entry for no chapter file; a legacy or
unwritten file under `--complete`; no page markers; a missing page; a page with no reading; no
prose ledger, or a malformed one; a cross-reference to no equation in a file with no formula;
a formula with no equations ledger or no second readings file, and one the check cannot find
in its page's reading (which shows the reading reaches the equation check);
a restatement that the other chapter file defines (must pass) and one nothing defines; a table
with no ledger, no crop, no reading, a second caption, or no caption; a clean table (must pass)
and one changed digit; a code block and a missing image; a listing
page with a half page missing, repeated, unnamed, on the wrong page or in the wrong order, or
with words beside its blocks; 14 raw-HTML texts that must fail
(`<b>`, `<div>`, `<word>`, `<sub-total>`, `<canvas>`, a lone `</span>`, `<br/>`, a comment, a
processing instruction, a declaration, CDATA, a `<div>` between a stray tick and another tick
a blank line away on each side, the same between two dollars, and one after a single tick that
only a double tick follows) and 7 that must pass (`x < y and z > w`, an autolink, `<p:q>`, a
tag in a code span, in a double-tick span, in a span over two lines of one paragraph, and in
`$a<b/2$`); a stray file in `thesis/`, `thesis/readings/`, `thesis/ledger/`,
`figures/` and `elements/` (twice); files whose names fit but that no check reads (a table
reading, tables ledger and `tables-judge.json` with no caption, a table reading for a caption
the file lacks beside one it has, `equations.json` and `equations-judge.json` with no formula,
a page reading and a ledger for a pending chapter and for the legacy one), while a formula's
and a caption's own files must pass; a diagram failure
reaching the verdict; an agent's prose, equation and table entry with no judge reading in the
tree's own judge file; each kind of `measure.py` failure mapped to its path, and an unknown one
kept; the exit code; and exit 2 when the scan is missing. Last, it checks the real
`ROADMAP.md` against the real page map, and each `LEGACY` file against its pin.

Each of its 28 guards was disabled in turn in a scratch run (the `if` made false, the loop
given nothing, the return emptied), and each of its two claims (which files a caption or a
formula makes read) was both dropped and made unconditional; each time the self-test failed:
32 of 32. Fourteen changes to the raw-HTML rule also each failed it: code spans and formulas
pairing across blank lines, every comment exempt, page markers not exempt, each of the
closing-tag, comment, processing-instruction, declaration and CDATA shapes removed, a space
allowed after `<`, no check after the name, no `-` in a name, code spans or formulas not left
out, and tick runs of unequal length pairing.

The self-tests of `validate_equations.py`, `validate_tables.py` and `validate.py` now run in
the pre-commit gate beside SE-28's two, the same way: `always_run`, both stages, no
dependencies, since all three need only the standard library; the config says what each
reads, found with an audit hook on file opens. `python tools/validate.py` itself is not a hook,
because it needs the scan. Every chapter PR runs it with the scan in place and quotes its last
line, as `AGENTS.md` says.

## Proof for SE-30: tables and figures in the prose check

Before this change a page with a table or a figure failed the prose check, a false alarm: the
pipe table's bars and the image link counted as printed text, and RapidOCR's reading held the
table's numbers and the figure's labels with nothing in the master to match. Now both sides
leave them out, the way displayed equations already were.

**How.** `mask_page()` in `tools/validate_prose.py` blanks, in the master, a table's caption
line and its pipe-table lines (the caption is the last `TABLE n.n` line above the table with no
other table between, as `validate_tables.py` pairs them) and every image link. In the reading
it drops every word whose box lies wholly inside the crop's region on the page, read from
`CROPS` in `tools/measure.py` with `ast`, so the check still needs only the standard library.
A table's region is the crop `table-n-n`; an image link's is its crop in `figures/`, or, for a
model's drawing in `elements/`, the crop its sketch sits in (`SKETCHES`). A crop's kind must
match what names it: a table crop (`table-n-n`) is left out only by its `TABLE n.n` caption and
pipe table on that page, and an image link to a table crop, directly or through a model whose
sketch sits in it, fails. Everything else stays
compared, so the mask cannot hide prose next to a table: it goes by the crop's own box, never
by how near a line is, and a word only partly inside the box stays.

A figure's caption is inside its crop on the page (FIG. 3.4 on p. 68), but no other check
reads it yet (that is phase 5), so it stays prose on both sides: in a figure's region, the
reading line that starts `FIG` and every word below its top are kept. A table's caption is
left out with the table, because `validate_tables.py` compares it with the crop.

It fails closed. A table or image whose crop is not in `CROPS`, whose crop is on another PDF
page, or a pipe table with no caption above it, fails as `region` and nothing of it is left
out. So does a table crop on the scan page that no `TABLE` caption with its pipe table on the
page claims, so a table deleted from the master cannot pass unseen: `validate_tables.py` runs
only for a caption it finds. A table's text repeated as prose, a dropped caption line, or a
dropped line beside the table, still has its other side, so it fails.

(Review round 2 found the gap this closes: with TABLE 4.4's caption and every pipe row deleted
and only an image link to `table-4-4.png` kept, the image link left the whole table out and
both the prose check and the full run passed. The p. 97 fixture no longer links the table's
crop, and plant G6 is that case.)

One change to the count. The page's prose character counts are now taken with every window
the ledger settles counted as the master has it. On p. 97 the only prose left is four scan
marks outside the crop: the page number "97." (its full stop kept RapidOCR's page-number rule
from dropping it) and three blots. Once the ledger settles them they are not printed prose, and
without this a page of one table failed the 10% band on 0 characters against 6.

**On the real pages.** [`tests/prose/regions/`](../../../tests/prose/regions/) holds printed
p. 68 (FIG. 3.4) and p. 97 (TABLE 4.4) as transcribed pages, their RapidOCR readings (made by
`validate_prose.py read --pages 68,97`, the same settings as phase 2's), the blind judge's
readings, a ledger and six plants. Checked by the prose check on `main` before this change,
with the same ledger, the two pages gave 8 FAIL lines: 6 windows pairing the image links and
table rows with the figure labels and cell numbers, and both pages' counts. Now:

| Page | Disagreements | Judge read | Settled by |
|---|---|---|---|
| p. 68 | "THREE" vs RapidOCR "THREE," (a pen stroke after the word) | `THREE`, plus a piece of the line above | `agent`, from the judge's crop: no comma is typed |
| p. 97 | nothing vs "d 97. / 4 / 3" (outside the crop) | `97`, then two empty lines | `agent`: the page number, which the marker carries, and blots |

The judge (a fresh Opus context with [the judge prompt](judge-prompt.md), opening only the two
crops) matched neither side exactly on either, so both would go to a person. The agent that
built this fixture settled them from the same crops instead, recorded as `by: agent`, not as a
person. Then the two pages pass: 0 FAIL.

| Plant | Page | What was planted | First FAIL line |
|---|---|---|---|
| G1 | 68 | The caption's second line dropped | `p. 68 line 5 [prose line] master "" vs second reading "LEVEL ONE / AND"` |
| G2 | 68 | The image link removed, so nothing names the figure | `p. 68 line 3 [prose missing] master "" vs second reading "TYPE XL / (2) (2) NCOPL(1)=1 / ..."` |
| G3 | 97 | The table's last row repeated as prose under the table | `p. 97 line 25 [prose changed] master "(3,100,110,110/1,2,2) 4 -2.7 0.022 38.3 0.147" vs ...` |
| G4 | 97 | Invented prose between the caption and the table | `p. 97 line 14 [prose changed] master "The values are listed below." vs ...` |
| G5 | 97 | The caption renumbered TABLE 4.5, which has no crop | `p. 97 line 8 [region] TABLE 4.5 has no crop region in tools/measure.py CROPS, ...` |
| G6 | 97 | The caption and every pipe row deleted, an image link to the table's crop kept | `p. 97 line 8 [region] image '../../../figures/table-4-4.png' shows the table crop table-4-4: ...` |

All six flagged. `python tools/validate_prose.py fixtures` prints this table and fails if the
two pages fail or a plant is not flagged; `python tools/validate.py fixtures` runs the same
pages and plants through the tree's `prose_fails` as the `prose-regions` case: the verified
pages exit 0 and each plant exits 1.

**The self-tests.** `validate_prose.py --self-test` adds a synthetic page with prose above and
below a table and a figure with a label and a caption, which must pass, and 14 cases that must
fail: a dropped prose line beside the table; the table's numbers repeated as prose; a word whose
box is only partly inside the table's crop; the figure's caption dropped; a table with no crop;
a crop on another page; a pipe table with no caption, with and without a table crop on the
page; a caption below its table; an image with no crop; the caption and rows deleted with an
image link to the table's crop kept; that image link beside an intact table; a table crop on
the page with no table in the master and nothing read inside it; and settled specks that must
pass the count while the same specks unsettled fail it.
`validate.py --self-test` adds a captioned table and a figure in the synthetic tree that must
give no prose or region FAIL, an image with no crop that must, and an image whose alt text
holds brackets, `![Ref. [41]](...)`, which the content check used to miss: its image pattern
is now the prose check's own, as is the pipe-line pattern, and `validate_tables.py` takes its
caption pattern from the prose check too, so the three cannot drift.

**Mutation check.** Each new guard was disabled in turn in place, with both self-tests run
each time: the missing-crop and other-page guards, the caption guard and the caption pairing
(any caption claims a table), the master-side blanking of a caption, of the rows and of an
image link, the reading-side table mask, the figure caption kept entirely or not at all, the
`FIG` line found by its first word, a word partly inside a crop counted as inside, the settled
count, `check_tree` not passing the regions on, the image pattern put back, an image link to a
table crop allowed, and an unclaimed table crop allowed. Each time a self-test failed: 17 of 17.

**Who settled it.** The prose ledger's `by` field now takes one of `blind judge`, `person` or
`agent`, and anything else fails. The self-test accepts an entry by each of the three and fails
one by any other value (case `ledger-by`); the existing malformed-entry case now has a valid
settler, so it tests only the side the scan takes. A `by` that is not a string, such as a
list, fails as `ledger` naming the entry instead of crashing (case `ledger-by-type`). With the
new guard disabled, with its string test removed, with `agent` dropped from the accepted
values, or with the side check disabled, the self-test fails: 4 of 4.

The phase 2 self-test cases and the fixtures of all three tools still pass, with no other output
changed.

The equation, table and program listing ledgers now have the same rule (SE-38), from the one list
in `tools/validate_prose.py`, with a `ledger-by` case in each self-test. With the guard disabled,
or with its string test removed, that tool's self-test fails: 6 of 6. No entry in
`thesis/ledger/` had another value.

## Proof for SE-31: pages with no printed number

The cover and the 16 dividers (`kind` `cover` or `divider` in `source/page-map.json`: the title
page; the acknowledgements, contents, list of tables and list of figures dividers; one before
each chapter, the references, the notation and each appendix) carry no page number, so no
marker could name them, and `validate.py` asked a chapter file only for its numbered pages.

**The rule.** Such a page starts with `<!-- page idx N -->`, N its PDF index in the page map,
the one name every page has. It fits the existing parser: the marker pattern gains one form,
and the page is a page like any other, with a reading `thesis/readings/rapidocr/idxNNN.json`,
its ledger entries and its windows. The printed numbers must still rise through a file; where
an unnumbered page goes is checked against the page map's order instead, the only order it has,
and that check now covers every marked page. A malformed form (`idx 020`) fails as a marker.

**Coverage.** `validate.py` now asks each chapter file for every page of its section, numbered
or not, so a divider left unmarked fails as a missing page. Every kind in the page map today
(`numbered`, `rotated_listing`, `cover`, `divider`) must be marked; none is exempt, and a page
of a kind the rule does not list fails the coverage check, so a new kind cannot slip through
unmarked. `validate_prose.py --section` gives the same page list, and the self-test checks the
two agree for every real section and that the real page map has 17 unnumbered pages.

**What is checked on a divider page:** its heading, through the prose check against the page's
RapidOCR reading, since the heading is all the page prints. The cover is checked the same way,
in full.

**On real pages.** [`tests/prose/dividers/`](../../../tests/prose/dividers/) holds the
acknowledgements divider (PDF index 3) and Chapter I's (index 20), transcribed as printed, with
their RapidOCR readings (`validate_prose.py read --pages "idx 3,idx 20"`), the blind judge's
readings, a ledger and four plants. RapidOCR read each heading exactly; each page has one speck
besides, read as a character. The judge read the first as nothing, which settled it; it read the
second, a blot below "INTRODUCTION", as `?`, so it would go to a person; the agent that built
this fixture settled it from the crop instead, recorded as `by: agent`. Then both pages pass:
0 FAIL.

| Plant | Page | What was planted | First FAIL line |
|---|---|---|---|
| U1 | idx 20 | A letter dropped from the heading | `p. idx 20 line 9 [prose missing] master "INTRODUCTON" vs second reading "INTRODUCTION / 3"` |
| U2 | idx 20 | The heading's second line dropped | `p. idx 20 line 7 [prose missing] master "CHAPTER I" vs second reading "CHAPTER I / INTRODUCTION / 3"` |
| U3 | idx 3 | The heading's spelling "corrected" | `p. idx 3 line 3 [prose missing] master "ACKNOWLEDGMENTS" vs ...` |
| U4 | idx 20 | The wrong chapter number | `p. idx 20 line 7 [prose extra] master "CHAPTER II" vs second reading "CHAPTER I"` |

All four flagged. `python tools/validate_prose.py fixtures` prints this table; `python
tools/validate.py fixtures` runs the same pages and plants through the tree's `prose_fails` as
the `prose-dividers` case: the verified pages exit 0 and each plant exits 1.

**The self-tests.** `validate_prose.py --self-test` adds a marked divider that must pass, and a
malformed `idx` marker, an unmarked divider, a divider out of page map order and a changed
heading, which must each fail. `validate.py --self-test` adds a divider to the synthetic tree's
Chapter I, so the clean tree now passes with one, and cases for the divider unmarked, placed
after p. 1, with its heading changed, with no reading, and of a kind the rule does not know.

**Mutation check.** Each guard was disabled in turn, both self-tests run each time: the `idx`
marker form loosened to allow a leading zero, and removed; the page map order check; unnumbered
pages kept out of the printed-number order; `--section` and the coverage check each asking only
for numbered pages; and the unknown-kind check. Each time a self-test failed: 7 of 7. A first
version also skipped the printed-number check for an unnumbered label; the mutation check showed
that skip could never matter, so it was removed.

## Proof for SE-32: the lists of tables and figures

The front matter lists the thesis's tables (pp. viii and ix) and figures (pp. x to xv) in
three columns: the number, the description and the page, with leader dots between. Before this
rule nothing said how to write them. Written one entry per line as "TABLE 3.1 ... 60", each
line would be read as a table caption with no table; written any other way, nothing would
check the page numbers.

**The rule.** A heading that is exactly `LIST OF TABLES` or `LIST OF FIGURES` opens a list
section, which runs to the next heading or the next `<!-- page idx N -->` marker. On each page
it holds one pipe table, headed exactly as printed (`| NUMBER | DESCRIPTION | PAGE |` for tables, as on pp. viii
and ix; `| FIGURE | DESCRIPTION | PAGE |` for figures, as on p. x), with one row per entry: `| 3.4 | Coupling in Level Four (Example 2) numbering of
degrees of freedom | 63 |`. The description is joined into one cell, a word broken at a line
end is joined, and the leader dots are left out. The scan prints no "TABLE" on an entry, and a
row starts with `|`, so neither caption rule (`TABLE n.n` for tables, `FIG. n.n` for figures)
can see one. A real caption keeps its meaning everywhere: the caption rules did not change.

**What is checked.**

- *The text, against the scan.* The prose check reads a list table as prose: only its pipes
  and its delimiter row are left out of the master, and only the leader out of the reading (a
  reading word of nothing but dots, and the dots ending the word before a line's last word
  when that word is a page number). Dots typed into the master still fail (self-test
  `list-leader-master`, plant LT7). The cost: a period the scan prints at the end of a
  description, right before the page number (`etc.`, `Ref.`), is dropped from the reading too,
  so a master that leaves it out is not caught.
- *The shape, failing closed.* A list table (`... | DESCRIPTION | PAGE`) outside a list
  section, any text or other table inside one (a real caption and table typed there
  included), a header that is not its list's printed one (`| NO. |`, `| x |`, or a figure list headed
  `| NUMBER |`), a delimiter row not as above, a row that is not `| number |
  description | page |` with a number like `3.1` or `A.1` and an arabic page, and a number
  listed twice each fail as `list`. A list table outside its section also stays a pipe table
  no caption claims, so the table rules fail it too.
- *Each entry, against the rest of the thesis* (`tools/validate.py`). Its page must be a
  printed page of the page map, in the section its number names (3.1 in Chapter III, A.1 in
  Appendix A); it must be the page of the table's or figure's crop in `CROPS`, and of its
  caption in any checked chapter file. An entry whose chapter file is checked must find its
  caption there. An entry whose chapter is not written yet, and which has no crop, cannot be
  cross-checked: it is listed in one NOTE per file, and fails under `--complete`. A list
  belongs in the front matter; one in any other file fails.

**On the real pages.** [`tests/prose/lists/`](../../../tests/prose/lists/) holds pp. viii and
ix, the whole list of tables (22 entries), transcribed as printed in this markup, with their
RapidOCR readings (`validate_prose.py read --pages viii,ix`), the blind judge's readings, a
ledger and nine plants. RapidOCR left most leaders out already; it read the roman page numbers
"viii" and "ix" as text, which `read` now drops like an arabic page number. The check found 11
disagreements: specks ("!!", "0", "FO"), a missed entry number (4.4) and hyphen, "aiffer-" and
"panei", a subscript lost from $\mu_v$, and leader dots. The judge read 6 exactly as the master,
which settled them, and the leader rule removed one more. The judge read the other 4 otherwise:
its crop is cut to the reading's words, so it leaves out what RapidOCR missed (the "-", the
"4.4", the subscript v), and it read a pen stroke ("!!") as `?`. The agent that built this
fixture read those 4 from a wider 300 DPI region and settled them as `by: agent`. Then both
pages pass: 0 FAIL.

Each entry's page was also checked against the scan itself: RapidOCR on each listed page and
its two neighbours found the caption "TABLE n.n" on the listed page for all 22 (TABLE 4.6 runs
on to p. 100, and the list gives its first page). So the printed list of tables agrees with
the thesis, and the cross-check will not fail a faithful transcription of it.

| Plant | Page | What was planted | FAIL lines |
|---|---|---|---|
| LT1 | viii | TABLE 4.4's page as 96 | `[prose changed] master "96" vs second reading "97"`, `TABLE 4.4 [list] listed on p. 96, but its crop is on p. 97`, and the same for its caption |
| LT2 | viii | 4.4 renumbered 4.3 | `[list] TABLE 4.3 is listed twice` |
| LT3 | ix | An entry typed as a paragraph under the table | `[list] text in a list section outside its list table` |
| LT4 | viii | The heading made plain text | `[list] a list table ... outside a LIST OF TABLES or LIST OF FIGURES section`, on both pages |
| LT5 | viii | A letter dropped from a description | `[prose missing] master "pattern" vs second reading "patterns"` |
| LT6 | viii | A whole entry dropped | `[prose line] master "" vs second reading "3.3 Level Two elements 62"` |
| LT7 | viii | Leader dots typed into the master | `[prose extra] master "patterns . . . . \| 60" vs second reading "patterns 60"` |
| LT8 | viii | "TABLE" added to an entry's number | `[list] a list row must be \| number (3.1, A.1) \| description \| page \|` |
| LT9 | ix | A page past the end of the thesis | `[prose changed] master "342" vs second reading "242"`, `TABLE A.1 [list] page 342 is not a printed page of the thesis` |

All nine flagged. `python tools/validate_prose.py fixtures` prints this table from the prose
check; `python tools/validate.py fixtures` runs the same pages and plants as the `prose-lists`
case, through `prose_fails` and the entry cross-check (`list_fails`), with the real page map,
the real `CROPS` and the two real captions of the SE-30 pages (TABLE 4.4 on p. 97, FIG. 3.4 on
p. 68): the verified pages exit 0 and each plant exits 1.

**The self-tests.** `validate_prose.py --self-test` adds a synthetic list page with leader
dots in its reading, which must pass and give its two entries, and a divider after it, which
must not be read as part of the list; and cases for a list outside its section, a wrong
header (`NO.`, `x`, `FIGURE` in a list of tables, `NUMBER` in a list of figures), a wrong delimiter row, `TABLE` in a number, a roman page, text in the section, a number
listed twice, a real caption and table typed into the section, and leader dots typed into the
master, which must each fail. `validate.py --self-test` adds `list_fails` cases for a clean
entry, an entry checked by its crop, an unwritten chapter's entry (a note, and a FAIL under
`--complete`), a page not in the page map, a page in the wrong section, a page off its crop, a
page off its caption, a caption missing from a checked chapter, a figure entry matched only to
FIG. captions, and a list outside the front matter; and synthetic-tree cases where a list table
in its section is not an orphan table, and without its heading is one.

**Mutation check.** Each new rule was broken in turn and both self-tests run each time: the 15
`# guard: list-...` conditions made never true (the prose of a list, the leader, outside,
header, delimiter, row, stray, twice, front matter, page, section, crop, caption page, caption
missing, unverified), plus the trailing-dot leader, the section ending at a divider, the list
table kept out of the tables (the rule removed), the list spans reaching the prose check, and
the table check's claim of a list table; and the header guard put back to the looser first
version (any first cell) and with the two lists' headers swapped. Each time a self-test
failed, on the case named for that rule: 22 of 22.

## Proof for inline formulas with no script

Phase 3 read an inline formula a second time only if it had a subscript or superscript. The
rest, such as $[\bar{K}]$, had only the prose check, which compares letters and drops accents:
RapidOCR does not read them reliably. So a bar, tilde or dot lost from an inline formula passed
every check.

Now every inline formula is checked against a blind reading. Listing only the accented ones would not have closed
the gap: once its bar is dropped, a formula has no accent, leaves the list and passes. The
self-test's `no-script` case holds both halves, and fails under that shortcut.

In the seven converted files that hold inline formulas with no script, that added 207 crops, each read blind
once. Fifteen formulas in 13 crops then disagreed with the master, and a second blind reader, the
judge, read those crops too. None was a mistake in the master:

| Why the reading differed | Formulas | Settled by |
|---|---|---|
| The crop also holds text beside the formula, or two formulas side by side | 10 | an agent, both readings having the formula as the master does |
| The mark for a diagonal mass matrix, read as plain brackets or as slanted strokes | 4 | an agent, from the 300 DPI page |
| The crop fell beside the letter (ν, p. 89) | 1 | an agent, from the 300 DPI page |

The judge settled none by itself, because it read each wide crop in full, as the first reader had.

Plant I3 adds a bar to $[K]$ on p. 28, and the check flags it. No fixture page prints an
accented inline formula with no script, so the lost bar itself is tested in the self-test and,
once, by hand on the converted chapters: each of
the 37 accented inline formulas with no script had its accent removed, one at a time, and the
check flagged 36. The miss is $\{\dot{u}\}$ on p. 11. It shares one crop with $\{u\}$, and the
ledger entry that settles $\{u\}$ against that crop also settles the changed formula. The
entry for $\{\dot{u}\}$ is then reported as stale, which is a NOTE and not a failure.

While reading these crops, a second gap of the same kind turned up. The comparison skipped the
small 3 of a cube root, so $\sqrt[3]{T}$ and $\sqrt{T}$ were equal. It is now compared, with a
self-test case. The one cube root in the converted chapters (p. 165) is right.

## Proof for the program listing

Appendix D prints the program on 18 sideways pages, 265 to 282, two sheets of line-printer
output on each. `tools/validate_listing.py` checks a half page against the scan, and
`tools/validate.py` runs it on every half page of `thesis/12-appendix-d.md`. It was proved first
on one half page, 273R, the right half of p. 273: 57 cards, 1,153 characters.

**The grid.** A line printer puts every character in a cell of one fixed grid. The tool turns
the page upright, finds the marks the size of a character, fits the grid to them, bends
included, and redraws each half page with every cell 20 by 32 pixels. The columns are then
measured, not judged by eye. The fit worked on all 36 half pages: cell edges hold at most 14%
of the ink that cell middles do. Ink that touches the edge of the page, such as the
scan's black border, is left out.

**The rules**, each with its own cases in the self-test:

| Rule | What fails |
|---|---|
| ink | A character on an empty cell; a blank on a cell with a character's worth of ink; a printed line above or below the text |
| sequence | A card whose printed name and number do not follow the card before, or a new name that does not start at 1 |
| form | Anything but a digit in columns 1 to 5 of a card that is not a comment |
| reading | A character that differs from a blind second reading |
| shape | A character that looks more like another kind than like the others of its own kind |

**The real half page.** Two agents read 273R blind. They gave the same text on 56 of 57 cards.
The check reports 28 items on it, all settled in `tests/listing/ledger.json`: 2 for a smudge, 2
where the second reading differs, and 24 by shape, all of them worn characters. A blind judge saw
the reported cells with no candidate shown, and its answer settles 24. An agent settled the other
4, for three characters the ink does not decide: the O of `NCOP`, the O of `NSO` and the B of
`B1(1)`, where the judge leaned to R or H. Other cards that print the same names settle them, and
a person should look at all three.

**One mistake the check found.** The pictures the two readers were given cut card LV22 1 short,
after `NS`. An agent filled in `NS1`. The judge did not see a 1 in that cell, and card LV22 89 on
p. 274 shows the name is `NSO`. The `picture` command now draws the whole width of a half page.
The committed second reading still ends at `NS`, as it was read.

`python tools/validate_listing.py fixtures` plants four errors and wants each one reported on its
own card, by the rule named:

| Plant | Rule |
|---|---|
| L1: an O for a 0 | reading |
| L2: an O for a 0, with the second reading making the same mistake | shape |
| L3: a card one column to the right, same in both | ink |
| L4: a dropped card, same in both | sequence |

**What the shape rule is worth.** Every 0 of the half page was changed to an O, one at a time,
in the text and the reading: the rule reported 25 of 36. The other way it reported 21 of 35, 33
of 51 for S to 5, and 4 of 35 for O to U. So it finds many shared misreadings and misses many.
The blind second reading is what mainly holds the characters. A mistake both readers make,
in a shape close to the right one, can still pass.

**The whole listing.** Appendix D has 36 half pages, 2,049 cards and 45,852 characters. Two
agents read each half page blind. One reading became the text, corrected against the scan where
they differed; the other is the committed second reading. The ledger
`thesis/ledger/12-appendix-d.listing.json` settles 1,504 items: 893 by a blind judge and 611 by
an agent. Of the agent's, 222 are smudges, specks and pen strokes. Most of the rest are worn
letters, settled by the same name printed clearly on other cards.

**What the thesis prints, it keeps.** The listing has slips of its own, such as `IF(I)` on cards
PANE 71 and PANE 81 where the array is `IE`, `IC=0` on card LVL3 69 where the cards after it count
with `IQ`, and a `DO 48` whose last card is labelled 46. PANE 28 prints `NUMAT`, but the number read
in is `NJMAT` on PANE 23 and PANE 64, with a clear J on both. CALP 26 writes `NS`, which that
subroutine never sets. The text keeps them all.

**I or 1, where the ink cannot say.** This printer draws the two alike, so the text has the one the
FORTRAN needs. On eight cards both readers typed `1` and only `I` works, such as the start of a loop
over the upper triangle, `DO 30 J=I,MAX` on card STAR 21. Each has a ledger entry with its reason.
The review found them; every card with an I or a 1 standing alone was then read again for sense.

**E or L, and T or 1, where the ink cannot say.** A worn E can print as an L and a worn T as a bare
upright, as they do in plain words such as ELEMENT and CONTINUE elsewhere in the listing. Six cards
turn on such a letter, and there too the text has the name the program needs: `NEND` on ALLO 37, and
`NEX1` on LVL3 68, 70, 71, 76 and 80. The review found them. A script then listed, for each
subroutine, every name that is set and never used, or used and never set. Its other finds are loop
counters, sizes nobody reads, and the slips above.

**The four upright pages.** Appendix C prints three input decks on pp. 258 and 259, and the
records of the SAP4 file on pp. 261 and 262: 222 printed lines, 2,434 characters, from the same kind
of printer. The same grid, reading and shape rules hold them. The pages are upright and shrunk to
their own sizes, so the grid's limits are wider, and a cell is named by its row and column. The
drawings and notes between the lines are left out by a box each, and drawn level lines by their
length. An agent typed the pages from the scan; two others each read two of them blind, from pictures with
numbered rows. They differed from the text in 3 places. In one the reader was right: row 29 of
p. 259 starts with a 0 that the text had left out as a mark. The ledger
`thesis/ledger/11-appendix-c.listing.json` settles 103 items, all by an agent: 89 marks on blank
cells, 2 differences and 12 worn shapes. Many worn digits are held by the drawing beside the deck,
such as the 8 of spring 18 on p. 259. Two deserve a person's look: a 0 filled with ink in
the mass density on p. 258, row 8, which the blind reader took for an 8; and the 8 of `ST8R21` on
p. 261. Row 46 of p. 259
prints node 44 where the drawing has 41. The text keeps the 44.

These pages have no deck names, and many rows hold only single digits set apart, so any mark the
size of a character that the text does not have fails, wherever it stands, until the ledger settles
it. To test the pages, each of their 222 lines was dropped, then moved one column right, then left
blank, in the text and in the blind reading alike. The check catches every one. A first version
missed four dropped lines, each at the foot of a page, and the review found over 40 that could be left
blank, which is why the rule covers the whole page.

**Settling the prose pages.** `validate_prose.py` run by itself does not know the listing. To cut
crops or settle pp. 263 and 264, give it a copy of the file that ends before p. 265, with
`--pages "idx 292,263,264"` and `--ledger thesis/ledger/12-appendix-d.json`.

## Proof for the blind re-reading

The prose check compares each page with one RapidOCR reading, so a slip both make passes. To look
for such slips, AI agents of two model families each read whole pages again from pictures of the
scan, without seeing the text. Each family read 274 pages: all 313, less the 18 of the program
listing, the 4 of printer output, and the cover and 16 dividers. A script listed every difference.
Those that were more than notation, such as `x` for a times sign, were then looked up on the scan.

| Page | What the text had | What the scan prints |
|---|---|---|
| 146 | "In this section" | "In this Section"; RapidOCR had the small s too, so the check passed |
| 51 | `Example 1`, `Example 2` | the same words, underlined |
| 79 | `Case A` to `Case D` | the same words, underlined |

No other word and no number in a table or in the prose had to change. A script also looked
for ruled lines under words on the same pages and found no other underline missing from the running text.

This does not prove there are no slips left. All the readers were AI agents, and an agent decided
the differences; no person took part. A misreading shared by the text and
both families would still pass.

## Decisions

2026-11-29 — ground truth for prose is two independent readings that must agree, the vision master and a committed RapidOCR reading, with the hand-checked pages as the test of the check — data: `docs/design/thesis-digitization/ocr-ab.md` → RapidOCR 89 wrong characters in 4,373, 55 of them in displayed equations, so outside equations it flags a few spots per page

2026-11-29 — a blind third vision reading of the span's crop settles prose disagreements by default, and a person sees only what it cannot settle — data: `docs/design/thesis-digitization/ocr-ab.md` → 34 RapidOCR errors outside displayed equations over 5 pages, about 7 a page, roughly 2,000 over the thesis; to be confirmed by phase 2's fixtures

2026-11-29 — equations get a second vision reading of the cropped band instead of RapidOCR — data: `docs/design/thesis-digitization/ocr-ab.md` → 55 of RapidOCR's 89 errors fall in displayed equations, and it cannot write overbars or tildes

2026-11-29 — the second readings are committed files and the check is standard-library code — judgment call (keeps the frequent check cheap and reproducible, as `ocr-ab/rapidocr/` already is)

2026-11-29 — chapter files carry `<!-- page N -->` markers — judgment call (the cheapest way to compare a page with a page; renders as nothing)

2026-11-29 — settled disagreements go in a committed ledger that pins the span it settled — judgment call (no question is asked twice, and a later edit reopens it)

2026-11-29 — a chapter's verified status is derived from the check, not stored; a model's `verified` field stays, per ADR 0001, and the check enforces it — judgment call

2026-11-29 — build our own checks on NumPy and the existing scorer rather than adopt an OCR, table or equation evaluation package — data: PyPI JSON API on 2026-11-29 → dinglehopper 0.11.0 requires `ocrd` (FastAPI, Docker client), CDM needs a LaTeX install, TEDS gives a score where an exact match is needed, GriTS is not packaged

2026-11-29 — `measure.py` holds heights to half a rounding step plus 2 px — data: `python tools/measure.py --check` → on the six verified models the measured heights differ from the hand measurement by up to 2 px (4.090 against 4.05 at 102.9 px per unit), so the bare rounding rule would fail models that were measured and overlaid by hand

2026-11-29 — `measure.py` holds x positions and dimension ticks to 0.15 unit — data: `python tools/measure.py` → the scan's node dots sit up to 0.118 unit off the even divisions the models place them on (TABLE 4.4, node at x = 0.882)

2026-11-29 — the blind third reading stays the default settler for prose disagreements — data: `python tools/validate_prose.py fixtures` → on the five reference pages it read 26 of 26 real disagreements as the reference does, and confirmed 0 of the 14 planted errors it was asked about (12 read as the scan, 2 split to a person)

2026-11-29 — the ledger accepts only settlements where the scan supports the master; a printed typo the master keeps is a `kept` entry that fails if it disappears — data: `python tools/validate_prose.py fixtures` → plant T1 ("2,6.1" corrected to "2.6.1") agrees with RapidOCR, so only the kept entry flags it

2026-11-29 — a reading line belongs to a displayed equation only if it has at most 3 characters, is not a connecting word, lies inside the equation line's horizontal span, and is within half a line height of a line that aligns with the equation (no cascade) — data: `python tools/validate_prose.py fixtures` → the rule absorbs only the superscript 1 of Eq. (2.17) on the reference pages; a rule on vertical distance alone also absorbed the "and" on p. 28 and missed plant L3

2026-11-29 — the judge reads crops in batches, one fresh context per batch, with real and planted crops shuffled together and named by hash — judgment call (one context per crop would cost a start-up per span; a batch still never sees either competing reading)

2026-11-29 — the judge runs at the Opus tier, the master's tier — judgment call (it settles the text of record, and the planted-error test is the only measure of it so far)

2026-11-29 — a dot's x is the centroid of its upper cap — data: `python tools/measure.py` → with whole-dot centroids, the hatching pulled the bottom-row dots of the TABLE 4.4 sketches left and down

2026-11-29 — displayed equations and inline formulas with scripts are checked by a blind second vision reading of their crop, compared as glyphs with their script position, and the blind third reading (the judge) stays the settler — data: `python tools/validate_equations.py fixtures` → the second reading and the judge each read 13 of 13 formulas as printed, all 14 plants were flagged, and the judge confirmed 0 of the 13 it was asked about

2026-11-29 — numeric tables are checked cell by cell against RapidOCR's reading of the committed crop, grouped by position, with the phase 2 judge settling disagreements — data: `python tools/validate_tables.py fixtures` → on TABLE 4.4 RapidOCR disagreed on 9 of 50 comparisons (specks, a missed "4", the ε headings), the judge read all 9 as the master, all 9 plants were flagged and the judge confirmed none

2026-11-29 — a displayed equation is found on its page by the RapidOCR alignment and anchored by the line where RapidOCR read its number — data: `python tools/validate_equations.py fixtures` → without the anchor, plant E8 (a lost minus in Eq. (2.15)) moved a half-misread line below the 50% mark and the equation could not be found

2026-11-29 — the inline-formula reading closes phase 2's limit X1, and covers only inline formulas with a subscript or superscript — judgment call (a formula without scripts prints nothing the prose glyph rule cannot already compare; plant I1 shows the X1 case is now caught) (scope replaced 2026-12-22: every inline formula is now read)

2026-11-29 — the equation judge is a third fresh context reading the same crop with the same prompt as the second reading — judgment call (an equation crop is already the smallest unit that can be read as maths; a narrower crop would cut scripts from their letters)

2026-11-29 — chapter files write a table as a "TABLE n.n" caption paragraph and the pipe table after it, one header cell per printed column, a spanning heading's words repeated in each column it spans — judgment call (it is the shape TABLE 4.4 already has, and it lets the header be compared per column)

2026-11-29 — `tools/validate.py` is the one command, and SE-5's Done when holds on it — data: `python tools/validate.py fixtures` → the verified diagram, table, equation and prose fixtures each exit 0, and each of the 10 diagram and crop, 9 table, 14 equation and 15 prose planted errors exits 1

2026-11-29 — the chapter files are `ROADMAP.md`'s list, paired in order with the page map's sections, and the run fails unless both give every row the same first and last printed page — data: `python tools/validate.py` → 13 files and 13 sections, every row agreeing (pp. i–xv to 263–282)

2026-11-29 — a chapter file not written yet is `PENDING` and passes; `--complete` fails it, and the "Faithful digitization" feature is done when `python tools/validate.py --complete` exits 0 — judgment call (every file that exists is checked in full and fails closed; failing the unwritten ones would keep `main` red for all of SE-4)

2026-11-29 — `thesis/00-front-matter.md` is `LEGACY`: not checked, pinned to the SHA-256 of its bytes, so any edit fails the run and the self-test until it is converted and the entry removed — judgment call (adding its markers now would need RapidOCR readings, a ledger and the table of contents, lists and unnumbered title and acknowledgements pages that SE-4's front-matter row transcribes; the pin exempts only today's bytes, and `--complete` still fails it)

2026-11-29 — `python tools/validate.py` is not a gate hook; every chapter PR runs it with the scan in place and quotes its last line, and the gate runs its self-test with those of `validate_equations.py` and `validate_tables.py` — judgment call, on two facts: the diagram check needs the 12,181,790-byte scan, which CI would download from Concordia's server on every run (`tools/fetch_scan.py`); and a chapter's readings, judge readings and ledger land over several commits, so a hook would fail every commit of a chapter branch but the last, and hooks are never bypassed

2026-11-29 — a prose ledger entry names its settler as `blind judge`, `person` or `agent` (an agent reading the crops after the judge split, which is not a person), any other value fails, and an `agent` entry is confirmed by a person before its chapter is called verified — judgment call (the ledger is the record of who decided what the scan prints, so an agent's settlement must not read as a person's)

2026-11-29 — a missing ledger fails, where the three tools read it as empty — judgment call (every `settle` command writes the ledger, so a chapter file without one has never been settled; an empty ledger file is the record that it was)

2026-11-29 — the prose check leaves tables and figures out of both sides: the caption line, pipe rows and image links from the master, and every reading word wholly inside the crop's `CROPS` region from the reading; a figure's caption stays prose — data: `python tools/validate_prose.py fixtures` → on pp. 68 and 97 the check went from 8 FAIL lines to 2 real disagreements, both settled, and all 6 plants (a dropped caption line, a removed image link, a table row repeated as prose, invented prose beside a table, a caption with no crop, a table shown only as its crop) still fail

2026-11-29 — the prose count band counts each ledger-settled window as the master has it — data: `python tools/validate_prose.py fixtures` → p. 97, a page of one table, failed the band on 0 master characters against 6 reading characters, all of them the page number and blots that the ledger settles

2026-11-29 — a page with no printed number is marked `<!-- page idx N -->` by its PDF index, every page of a section is marked whatever its kind, and a kind the rule does not list fails coverage — data: `source/page-map.json` → 17 pages have no printed number (1 `cover`, 16 `divider`), and the PDF index is the only name every page has

2026-11-29 — a divider page is checked by the prose check, which on that page compares just its heading — data: `python tools/validate_prose.py fixtures` → on PDF pages 3 and 20 RapidOCR read both headings exactly, the only disagreements were two specks, both settled, and all 4 planted heading errors fail

2026-11-29 — the lists of tables and figures are a pipe table per page under a `LIST OF TABLES` or `LIST OF FIGURES` heading, headed and numbered as printed, read as prose, with each entry's number and page checked against the page map, the crops and the captions — data: printed pp. viii and ix (PDF indexes 11 and 12) → the entries print no "TABLE", in three columns NUMBER, DESCRIPTION, PAGE; in this markup the check gave 11 disagreements and 0 FAIL once settled, and RapidOCR found each of the 22 tables' captions on its listed page

2026-11-29 — a list's leader dots are left out of the master and out of the reading — data: `python tools/validate_prose.py fixtures` → RapidOCR read the leaders as nothing on most rows and as one or a few dots on others, and the judge read 11 dots where RapidOCR read one; leaving them out of both sides removed those windows, and plant LT7 (dots typed into the master) still fails

2026-11-29 — a list entry whose chapter is not written yet, with no crop, is a NOTE, and a FAIL under `--complete` — judgment call (it cannot be checked against a caption that does not exist yet, and failing it would block the front matter's conversion, SE-40, until every chapter is written; its text is still checked against the scan)

2026-12-22 — every inline formula is read a second time, not only those with a script or an accent — data: the self-test's `no-script` case → with only accented formulas listed, $[\bar{M}]$ leaves the list with its bar and the lost bar passes; cost accepted: 207 more crops to read in the seven converted files that hold inline formulas with no script; revisit if a chapter's readings become the slow part of converting it

2026-12-22 — a stale ledger entry stays a NOTE — data: removing each of 37 accents in turn → one passed, on p. 11, where two formulas share a crop and the stale entry was the only sign; cost accepted: in a crop two formulas share, one can be turned into the other unseen; revisit when another shared crop is settled

2026-12-22 — the listing's second reading is a blind vision reading, not RapidOCR, and columns are held by the print grid, not by a reader — data: `python tools/validate_listing.py fixtures` → two blind readers agree on 56 of 57 cards, the grid puts all 1,153 characters on ink, and all 4 plants are flagged; cost accepted: 36 half pages to read twice; revisited 2026-12-23: all 36 half pages are read and the readers' differences settled, so it stays

2026-12-22 — Dial (calibrate, then fix): the shape rule reports a character when another kind fits better by more than 0.05 — lives: `MARGIN` in `tools/validate_listing.py` — data: half page 273R → 0.03 gives 55 reports and finds 32 of 36 planted O for 0, 0.05 gives 24 and 25, 0.1 gives 16 and 2 — moves on: the reports per half page and the share of planted swaps caught; adjusted by: the agent converting Appendix D; fixes when: its first four half pages are settled (fixed 2026-12-23, next entry)

2026-12-23 — the shape rule's margin is fixed at 0.05 — data: all 36 half pages, 45,852 characters → 0.03 gives 1,638 reports and would report 1,142 of 1,421 zeros if typed as O, 0.05 gives 981 and 662, 0.1 gives 382 and 46; cost accepted: a shared O for 0 passes about half the time; revisit if a mistake of that kind is found in the listing

2026-12-23 — a shape between 0.049 and 0.05 (`NEAR`) may have a ledger entry and needs none — data: the E of card ENEL 92 scores 0.04997 on one computer and over 0.05 on GitHub's, so the full check failed on one and not the other; the 15 characters from 0.0495 to 0.05 now have entries; cost accepted: an entry in that band is not reported when it stops being needed; revisit if two computers disagree again

2026-12-23 — a listing page holds two code blocks named by their half pages, and every other check sees them blank — data: `python tools/validate.py --self-test` → its listing cases; cost accepted: `validate_prose.py` run alone on Appendix D needs a copy without the listing; revisit when another file holds a listing

2026-12-23 — the four upright pages of printer output keep `kind` `numbered` and get a mark of their own, `printout`, in the page map — data: they also hold prose and an image link, which `rotated_listing` forbids, and pp. 261 and 262 have headings the prose check still compares; cost accepted: a second way to say a page holds a block; revisit if a third kind of page needs one

2026-12-23 — `review_sheet.py --all` leaves the listing's ledger out and prints how many agent-settled entries that is — data: 611 such entries, 222 of them smudges, would fill most of a 30-entry sample; cost accepted: that sample says nothing about the listing; revisit when a person is to check the listing

2026-12-23 — an `agent` entry fails unless the blind judge has read its crop — data: of 591 agent entries in the prose, equation and table ledgers, 36 had a crop the judge had not read, 40 crops in all; a fresh blind reading of those 40 changed nothing in the master: apart from parts the crop cuts off, it read 3 otherwise, `x_i` for x with subscript 1 on p. 19 and plain brackets for the diagonal mass matrix mark in Eqs. (2.19) and (2.20), which the entries' evidence now says; cost accepted: an entry with no crop, such as the listing's 611, is not covered; revisit when a ledger entry without a crop turns out wrong

2026-12-23 — a line-end hyphen stays when the chapter's own readings print the same two words hyphenated inside a line — data: over the 12 chapter files converted by then the rule flags nothing that is right, and it protects 8 of the 13 compounds kept at a line end; a word list from outside would need a new dependency and would still not know "panel-element" words; cost accepted: 5 compounds stay unprotected; revisit when a wrong join is found by a reader

2026-12-23 — a line holding only a list marker, one letter or digit in round brackets, is never part of an equation — data: `python tools/validate_prose.py --self-test`, cases `script-tag` and `script-marker` → a dropped "(1)" passed before; no page of the 12 chapter files converted by then changes; cost accepted: a script printed in round brackets on a line of its own would be reported; revisit if one is

## Limits and open findings

- **The listing: a speck can hide one character.** One inked cell alone, past the end of a line,
  is taken for a speck and not reported. A single character missed there by both readers would
  pass. The form and sequence rules do not see it either. The four upright pages have no such gap:
  every inked cell there is reported.
- **The four upright pages: the drawings are not typed.** The hand-drawn boxes, arrows and notes
  are only in the crop.
- **The listing: a worn mark inside a line can be dropped unseen.** A blank may stand on up to 39
  core ink, so a faint comma or full stop that both readers miss is not reported.
- **The listing: nothing is read under the page number.** The box around it, about 5 columns by 4
  rows, is blanked in the check and in the readers' pictures, so a character there would be missed.
  On the 18 listing pages it holds only the number; the nearest character, on p. 266, ends
  just outside it.
- **The listing: I and 1 are one kind for the shape rule**, because this printer's two look the
  same. Only the sense of the FORTRAN tells them apart. An agent has read every card with a lone
  I or 1 for that, but the program has been run on two plates only, so one that still
  makes sense could be wrong.
- **The listing: a character of a kind typed fewer than three times is not checked by shape**,
  since there is no average to hold it against. In the whole listing that is `"` and `:`, two of
  each. A character both readings mistake for such a rare kind passes if its cell has ink.
- **The listing: `place` is a help, not a check, and it often stops.** Given every word of the 36
  half pages, it puts them all back on 5 of them. On 9 it counts ink at the page's bottom edge as
  a card and stops; on 21 a speck or a worn letter leaves a word with no run of ink its length,
  and it stops on that word. On one, 281L, it puts a card number on a speck. The columns are then
  set by hand, and the five rules check them either way.
- **The listing: no review page.** `tools/review_sheet.py` cannot show a listing entry yet, so a
  person has no page for the 611 agent-settled entries of Appendix D or the 103 of Appendix C.
- **Agent-settled ledger entries.** An entry `by: agent` was settled by an agent, not a person.
  A person should confirm each one before the chapter it belongs to is called verified.
  `python tools/review_sheet.py thesis/ledger/<file>.json` writes a local page with each one
  beside its place on the scan, and `--all --sample 30` draws 30 in all, from all the ledgers
  together, to estimate how often the agent was wrong. The answers go to a file; the tool
  never edits a ledger.

- **Resolution.** `measure.py` cannot see a change smaller than its tolerance: half a step plus
  2 px is 0.044 unit on the (100,101/2) sketch and 0.063 on the (3,100,110,110/1,2,2) sketch,
  so a one-step (0.05) edit to the second passes. Every defect SE-1 found was 0.2 unit or more.
- **Four heights round to the next step by the written rule.** Measured by `measure.py`, the
  FIG. 3.4(b) top edge is 5.136 (rounds to 5.15, model 5.1), the (100,101/2) band line 2.779
  (2.80, model 2.75) and top edge 4.090 (4.10, model 4.05), and the (3,100,110,110/1,2,2) top
  edge 8.033 (8.05, model 8.0). Each is within 2 px of the model. The hand note for the
  (100,101/2) sketch gives a 209 px box and 421 px height, which fits a unit taken from the box
  width (104.5 px) rather than from the bottom node dots (102.9 px). The models are left as
  they are; whether to restate them by the script is the maintainer's call, and the check
  prints these four as notes until then.
- **Horizontal line extents** are not measured, and text labels are not read yet (phase 2 adds
  the RapidOCR reading for them).
- **The sketch regions are set by hand**, one box per model in `SKETCHES`. Each new model needs
  its box, and the check fails until it has one.
- **The scan is needed.** `measure.py` and `validate.py` exit 2 without
  `source/Peter-Thesis.pdf`, so neither full run is in the pre-commit gate; their self-tests
  are (phase 4's decision). A chapter PR that skips the full run is caught only by review.
- **Prose on a page with a table or a figure (closed by SE-30).** Each table and figure is
  left out of both sides by its crop's region. What is left: the labels inside a figure are
  checked by no text reading yet (phase 5, and `measure.py` measures only geometry); a figure
  caption is found in the reading by a line starting `FIG`, so a caption RapidOCR misreads
  there fails as a false alarm; a table continued on another page needs its own continued
  caption and crop (SE-44), and a figure with no crop in `CROPS` fails as `region` until it
  has one; and `validate_equations.py` still aligns the whole page to find a formula, table
  and all. It aligns a formula's Greek letters as the glyphs RapidOCR reads (`σ`, not the
  letters of `\sigma`, SE-44), so the crop of `$\sigma_y$` does not take in the word before
  it; the prose check still spells them out.
- **Pages with no printed number (closed by SE-31).** The cover and the 16 dividers are
  marked `<!-- page idx N -->` and checked by the prose check like any page. A divider holds
  only its heading, so that is all that is compared there; a divider's heading is not yet
  checked against the table of contents (phase 5's headings check). The marker carries the PDF
  index, so a page map rebuilt with a different index would move every such marker.
- **The front matter's lists of tables and figures (closed by SE-32).** They are pipe tables
  in a list section, read as prose, with each entry cross-checked. What is left: an entry is
  cross-checked against its caption only once its chapter is written, so until then only the
  prose check, the page map and any crop hold its page (a NOTE lists the rest, and `--complete`
  fails them). The list of figures was not checked against the scan the way the list of tables
  was, so if the thesis lists a figure on a page other than its caption's, a faithful
  transcription would fail the cross-check with no way to keep it; that would need a rule like a
  `kept` entry. An inline formula in an entry ($k_v = 10^n$) needs the equation check's second
  reading too. The list is not checked for completeness (a caption with no entry), since the
  prose check already fails a dropped row.
- **Not checked by `validate.py`:** that `elements/*.svg` and `*.preview.png` regenerate from
  their JSON (only that the JSON exists), and a stale ledger entry, which is a NOTE, as in the
  three tools.
- **Prose: subscript or superscript.** The glyph rule counts $K_{22}$ and $K^{22}$ as the
  same three characters, and RapidOCR cannot tell them apart, so the prose check alone misses
  a script moved up or down (plant X1). Closed by phase 3: `validate_equations.py` reads every
  inline formula a second time and flags it (plant I1).
- **Prose: a wrong hyphen join.** A hyphen ending a reading line may be dropped for free unless the
  same chapter prints the two words hyphenated inside a line. Of the 14 compounds the chapters keep
  at a line end, that protects 9. The other 5 are never printed that way in their chapter, so a
  wrong join of one still passes: "to-floor" (p. 6), "deformation-shapes" (p. 30), "super-element"
  (p. 31), "non-identical" (p. 174) and "y-direction" (p. 253). The opposite slip, a broken word
  that keeps its hyphen ("develop-ment"), passes too.
- **Prose: a correction every reader makes.** "2,6.1" written "2.6.1" is caught only if the
  ledger keeps it. The separator-shape check of phase 5 is what finds such typos to keep. The
  blind re-reading above found one such slip, on p. 146.
- **Prose next to an equation.** A reading line of at most 3 characters, inside an equation
  line's horizontal span and within half a line height of it, is treated as one of the
  equation's scripts unless it is a connecting word or a list marker. So the master dropping a printed token of
  3 or fewer characters that sits that close, inside the equation's span, and is not on the
  connecting-word list or a marker would be missed. A reading line whose characters mostly align with the
  equation's own glyphs also counts as part of the equation. So a list marker printed on the
  equation's own row, `(1)  [A] = [B]`, would be missed if the master dropped it; a marker on a
  line of its own is not. No chapter page prints one that way.
- **Five pages.** The judge's 0 errors are on 26 real and 15 planted spans. The ledger records
  each verdict, so its record over the chapters is the measure from here on.
- **Equations: one model family reads twice.** The second reading, the judge and the master
  are all vision readings of one model family, so a misreading they share would pass. On the
  fixtures neither reading disagreed with the master once, which shows they read these 13
  formulas right, not that they would disagree where the master errs the way they do. The
  `ocr-tag` check and the restatement check are the parts that share nothing with that family.
  The judge has settled 16 real equation disagreements in the chapters, on top of the 14 plants.
- **Equations: what is not read twice.** Maths typed as plain prose, outside `$...$`, is left
  to the prose glyph check. Equation numbers must look like (n.m) or (n.ma), or (A.1) in an
  appendix. A cross-reference in prose that ends a line at
  the right margin after a word other than "Eq.", "Eqs.", "and", "or" or "to" is taken for an
  equation number and fails `ocr-tag`, a false alarm, never a miss.
- **Equations: a formula RapidOCR cannot place** fails `locate`; the fix is a reading, never
  a skip.
- **Tables: whitespace is not compared.** "(100, 101/2)" with a space (SE-1 issue 13) prints
  the same characters as "(100,101/2)", so the check cannot see it.
- **Tables: the sketch column is not read.** Only the parenthesised labels in the first
  column are compared; anything else RapidOCR finds there (on TABLE 4.4, specks read as "1"
  and "7") is ignored, since the sketches are checked by `measure.py`.
- **Tables: layout assumptions.** A number column needs a number in at least half the rows; a
  printed row needs two cells, and a row where RapidOCR read only one would be taken for a
  stray, so the row count fails. Both fail the check rather than pass it. A table continued
  on another page is checked part by part (SE-44).
- **Tables: two neighbouring labels that print the same are one group** (SE-44). TABLE 4.6
  (continued) prints `4 x (1,101/2,2)` over two groups of rows in turn; the label check
  merges them, so its group numbers after them are off by one and the third label is
  compared with the second. The items fail and are settled by a person with the scan; a
  label check that keeps equal neighbours apart is open.
- **Tables: a sparse column's value joins the row above it** (SE-44). A value of a column
  filled in under half its rows is put in the last row starting above it. A value printed
  far below its row is compared in the wrong row and fails.
- **Tables: a blank master cell is compared as blank** (SE-43). A number column may leave
  cells blank, as TABLE 3.4 does in rows 13 to 18. A value the master drops as a blank shows
  only if RapidOCR reads it, as a stray cell.
- **Tables that number their rows: the edge between header and body** (SE-43). A grid row
  with no cell in the number column is not a printed row, and a row wholly above the first
  printed row is compared as header text, not as a stray cell. A mark there passes if the
  master's header holds the same characters. A row that reaches into the body is still a
  stray. A printed row whose number RapidOCR lost is not counted, so the row count fails.
- **Tables that number their rows: no label check** (SE-43). The first column is compared
  by the cell check instead.
- **Tables: a ledger entry for a table no caption claims is reported nowhere** (SE-43). The
  stale-entry note lists only the checked table's own entries. Such an entry cannot settle
  anything.
- **Tables with no number column: word position is not checked** (SE-55). Words are compared
  as multisets, so a word moved to another cell, or two cells swapped, passes. This was
  accepted for TABLES 3.1, 3.2, 3.3 and 3.5, whose words are labels and remarks, not
  numbers.
- **Tables with no number column: a sketch box hides everything in it.** A word RapidOCR
  reads wholly inside a `SKETCH_REGIONS` box is not checked, so a box must hold only the
  sketch. On TABLE 3.5 the sketches' upside-down inner labels read as garbage and need one.
- **Tables with no number column: merges go to a person.** RapidOCR sometimes merges two
  words ("3.Stages") or splits one; the judge is offered one word's swap at a time, so such a
  segment cannot match the master and must be settled by a person. Pairing is greedy, top to
  bottom, so a garbled segment can take a missing word another segment needed; that only
  changes what the judge is offered, and the check still fails until each item settles.
- **Tables with no number column: two header cells that open with the same word** count
  that word once, as a spanning heading. If the scan prints it in both, the check fails and a
  person settles it; it never passes wrongly.
- **Tables: `--rotate` is tested only with the wheels.** The `sideways` command runs RapidOCR,
  so pre-commit does not run it; the self-test covers the turn and the option without it.
- **An agent's entry with no crop has no judge reading, and passes** (SE-65). Some entries have
  nothing the judge could read: 15 equation numbers RapidOCR missed or misread, 24 table words it
  dropped or ran together, most of them in TABLE 3.1, and the listing check's 714 (611 in
  Appendix D, 103 in Appendix C), whose entries name no crop. The rule says only that the judge read the crop, not that it agreed: an agent may settle
  against the judge, and the entry's evidence says why.
- **Tables: header judge crops.** A column's crop holds the heading spanning it and the
  column's own band, which can show a sliver of the neighbouring heading; the judge prompt
  says to ignore slivers, and on TABLE 4.4 it did.
