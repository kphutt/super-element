# Prose OCR: vision model against RapidOCR (SE-2)

The chapter pass needs one way to turn typewritten page images into text. This compares a
vision model (Engine A) with a local OCR engine, RapidOCR (Engine B), on five hand-checked
pages, and picks one.

**Decision.** Use the vision model, at the Opus tier, for the chapter pass. Keep RapidOCR as
a free, independent second reading that flags where to look, not as the text.

2026-11-29 — prose OCR for the chapter pass is a vision model (Opus tier) reading each page with the committed prompt — data: `python tools/ocr_ab.py score` over 5 reference pages, 4,373 characters → vision-opus 1 wrong character (0.02%), RapidOCR 89 (2.04%)

## The reference pages

Five typewritten pages, each a different kind of prose page. Each reference is **one careful
reading** of the scan, not two independent ones.

| Printed page | PDF index | Kind | Reference made by |
|---|---|---|---|
| p. 2 | 22 | Dense prose, many line-end hyphens, quoted terms | Hand-checked for this row |
| p. 8 | 28 | Underlined heading, a real compound split at a line end ("large-" / "panel"), a citation | Hand-checked for this row |
| p. 10 | 30 | Numbered list items "(1)" and "(2)" | `docs/conversion-sample.md` (SE-1) |
| p. 28 | 49 | Inline symbols ($[K]$, $m^{\underline{th}}$), stacked and tagged equations, a typo in the heading, a page-final hyphen | Hand-checked for this row |
| p. 38 | 60 | Prose, a heading and long matrix equations | `docs/conversion-sample.md` (SE-1) |

The references are in [`ocr-ab/reference/`](ocr-ab/reference/). The new three were read line
by line from the 300 DPI render, with zoomed crops for every subscript, overbar and doubtful
mark.

**The PDF index offset is not +20 through Chapter II.** Reading the printed number on each
rendered page gives +20 for p. 1 to 10, +21 from p. 11 (the Chapter II divider at index 31
has no number) and +22 from p. 34 (the Chapter III divider at index 55 has none). p. 28 is
therefore index 49, not 48.

Two characters in the references are judgement calls, both kept as printed:

- **p. 28 heading "2,6.1".** The first separator has a comma's tail, unlike the round period
  after the 6. All three engines wrote "2.6.1", the number the text implies. The reference
  keeps the typo, as the faithful-copy rule says.
- **p. 38, Eq. (2.16), $[K_{11}]$.** The second subscript is a broken glyph: only a curved
  lower stroke printed. The reference reads it as 1, as SE-1 did. Sonnet read ";", RapidOCR
  ",", and Opus wrote 1 while flagging it as damaged. If this glyph is ruled unreadable, every
  count below for p. 38 changes by at most one.

## The engines

**Engine A, a vision model.** A fresh subagent read only the page images: the whole page at
150 DPI and four overlapping full-width strips at 300 DPI. It never saw the references. The
fixed prompt is [`ocr-ab/vision-prompt.md`](ocr-ab/vision-prompt.md); its examples were chosen
so none comes from a reference page. It ran at two tiers, Opus and Sonnet, since the tier sets
the cost of the chapter pass. Outputs are in [`ocr-ab/vision-opus/`](ocr-ab/vision-opus/) and
[`ocr-ab/vision-sonnet/`](ocr-ab/vision-sonnet/).

**Engine B, RapidOCR 3.10.0** (onnxruntime, PP-OCRv6 small detection and recognition, all
bundled inside the wheel). Installed wheels-only into a throwaway environment from
[`tools/requirements-ocr-ab.txt`](../../../tools/requirements-ocr-ab.txt), which pins every
package by hash with a 7-day cutoff: every file of every pin, model weights included, was
uploaded to PyPI before 2026-12-18T00:00:00Z. That was checked against PyPI's upload times on
2026-11-30, and again on 2026-12-10 and 2026-12-25 when the cutoff moved to take newer
releases of packages RapidOCR needs, and every pinned digest is one PyPI publishes. (A first pin, made on 2026-11-29
with a bare date as the cutoff, let in charset-normalizer 3.5.3 from 2026-11-23; a second
pin, with a cutoff of 2026-11-22T00:00:00Z, went back to 3.5.2, from 2026-09-30, and the
current pin is 3.5.3 again. RapidOCR's output from a fresh hash-checked install is identical.)
The lock has installed RapidOCR 3.10.1 since 2026-12-25. It gives the same words, boxes and
scores as 3.10.0 on the five reference pages and on TABLE 4.4, so the committed readings stay
as 3.10.0 made them. Its output is
in [`ocr-ab/rapidocr/`](ocr-ab/rapidocr/).

`tools/ocr_ab.py` adds the minimum any local pipeline would need: group boxes into lines,
drop boxes under 0.5 confidence, drop the page number, and join a line-end hyphen when the
next line starts lower-case. One setting was changed after a first run on these same pages:
the 180-degree text classifier is off. With it on, RapidOCR read whole lines upside down as
garbage and scored 336 wrong characters (7.68%), 131 of them on p. 2. Every page is upright,
so turning it off is the normal setting, but it was chosen with the test pages in view.

## How errors are counted

The rules of [`docs/conversion-sample.md`](../../conversion-sample.md), applied by
`python tools/ocr_ab.py score`: both texts are rendered to the characters they print, then
compared by edit distance. Whitespace never counts. Punctuation, symbols, subscripts and
accents do. Heading and blockquote markers, `**` and backslash escapes are dropped as
markup; any other Markdown, such as single `*` or `_` emphasis or a list marker, would count
as characters, and no committed output uses it as markup. LaTeX counts as its printed glyphs, so an
overbar is one character and $K_{22}$ is three. A Unicode subscript such as "₁" counts the
same as `_1`. A line-end hyphen joined into its word is the intended output. Line breaks and
line layout inside equations are not counted.

The character totals here are lower than SE-1's (652 against 756 on p. 10, 759 against 917 on
p. 38) because these counts leave out every space.

## Results

| Page | Characters | RapidOCR | Vision, Opus | Vision, Sonnet |
|---|---|---|---|---|
| p. 2 | 1,166 | 4 (0.34%) | 0 | 0 |
| p. 8 | 1,051 | 8 (0.76%) | 0 | 0 |
| p. 10 | 652 | 7 (1.07%) | 0 | 0 |
| p. 28 | 745 | 48 (6.44%) | 1 (0.13%) | 1 (0.13%) |
| p. 38 | 759 | 22 (2.90%) | 0 | 1 (0.13%) |
| **All** | **4,373** | **89 (2.04%)** | **1 (0.02%)** | **2 (0.05%)** |

Where the errors fall:

| Engine | In words | In prose punctuation | In inline math | In displayed equations |
|---|---|---|---|---|
| RapidOCR | 25 | 7 | 2 | 55 |
| Vision, Opus | 0 | 1 | 0 | 0 |
| Vision, Sonnet | 0 | 1 | 0 | 1 |

The vision errors are the two judgement-call characters above: both tiers wrote "2.6.1",
and Sonnet wrote ";" in $K_{11}$.

RapidOCR's errors, by type:

- **Scan specks read as characters (most of its prose errors).** Stray apostrophes, commas,
  full stops and accents ("ordèr", "purposè") from dust on the scan, and lone digits from
  blots in the margin.
- **Symbols and equations.** It cannot write LaTeX, so overbars and tildes vanish, K becomes
  Greek κ, subscript zeros become "o" or "。", and the stacked Eq. (2.29) came out scrambled.
  These are 55 of its 89 errors.
- **Layout.** RapidOCR gives only lines of text, so it loses headings and paragraph breaks,
  which the scoring does not count but the chapter files need. The one hyphen error,
  "large-" / "panel" becoming "largepanel", is not RapidOCR's: RapidOCR read "large-"
  correctly, and the simple join rule in `tools/ocr_ab.py` (drop a line-end hyphen when the
  next line starts lower-case) cannot tell a real compound from a broken word. Any pipeline
  built on a line-based engine needs a better rule, such as a word list, there.

## Time and cost per page

| Engine | Wall time per page | Cost |
|---|---|---|
| RapidOCR | 1.1 to 2.4 s on one desktop CPU, over two runs | None |
| Vision, Opus | 13 to 18 s | About 32,000 tokens |
| Vision, Sonnet | 4 to 8 s | About 32,000 tokens |

Vision time is from timestamps the subagents took around each page. Tokens are the
subagent's whole run divided by five (about 158,000 for each tier), so they include its fixed
start-up cost. At that rate the 313 pages need about 10 million tokens and under 2 hours at
the Opus tier; both are within the existing plan, with no new monthly bill.

## Recommendation

**Use the vision model at the Opus tier for the chapter pass.** On clean prose both tiers
made no errors. They differ only on one damaged glyph, where Opus also flagged its doubt, and
the transcription is the base for everything downstream, so the stronger tier is worth its
extra seconds. RapidOCR made 89 times as many errors and cannot write the LaTeX the master
needs, so choosing it would mean a second pass over every equation anyway.

**Keep RapidOCR as an independent second reading, for SE-5.** The references and Engine A
share a model family, so a blind spot they share would not show up here. RapidOCR is a
different engine, free and fast, and its prose errors are mostly specks: comparing it with the
vision text outside equations would flag a few spots per page for a person to check against
the scan. That is a design input for the validation system, not part of this choice.

**What the chapter pipeline does with inline math and symbols:**

- The vision prompt writes inline symbols as `$...$` and displayed equations as
  `$$ ... \tag{n}$$`, so equations land in the master as LaTeX in the same pass as the prose.
- Never correct the mathematics or a typo. "2,6.1" is what all three engines got wrong
  together: each wrote the number the text implies. The validation step needs a check that
  catches a "correction" that no engine disagrees about, such as comparing heading and
  equation numbers with the table of contents and their neighbours.
- A glyph that cannot be read with confidence, like the broken subscript in Eq. (2.16), keeps
  the reading in LaTeX and gets a PNG crop of the equation beside it, with a note. That is
  ADR 0001's rule for ambiguous equations, applied per glyph.
- If RapidOCR were chosen instead, every equation would still need a vision or hand pass,
  since its symbol errors are systematic (no overbars, no tildes, κ for K).

## Limits

- Five pages, 4,373 characters, from Chapters I to III. No Greek letters, tables, figure
  captions or FORTRAN; those get their own checks in the chapter rows.
- One reading per reference. Every place where an engine disagreed with a reference was
  looked at; the four that were not plainly a speck or a misread were zoomed against the scan,
  and none showed a reference error.
- The vision model was run as a subagent in this repository's tooling, not through a
  standalone script, so its run is reproducible from the prompt and images but not by one
  command.

## Reproduce

```sh
pip install --only-binary=:all: --require-hashes -r tools/requirements-ocr-ab.txt
python tools/ocr_ab.py render <scratch-dir>      # page images, 300 DPI, plus strips
python tools/ocr_ab.py rapidocr <scratch-dir>    # Engine B, rewrites ocr-ab/rapidocr/
# Engine A: give a fresh vision model ocr-ab/vision-prompt.md and the page images
python tools/ocr_ab.py score -v                  # the tables above, plus every error span
```
