# Thesis digitization — brainstorm

Exploration scratchpad for converting the scanned thesis into a structured Markdown master.
Messy by design; settled calls graduate to `docs/decisions/`.

## Method (validated in `docs/conversion-sample.md`)

- Master format = Markdown; `pandoc` for delivery formats. (→ ADR 0001)
- Per-content handling:
  - Prose → Markdown text (the typewriter font OCRs well).
  - Equations → inline LaTeX; gnarly / ambiguous → PNG crop.
  - Figures → PNG ground-truth crop (300 DPI) + caption transcribed for search.
  - Tables → kept **whole**: full PNG + a live numeric table under the shared header. Never
    split a table so rows lose their header; no sketches embedded in cells.
  - Finite-element diagrams → structured JSON (source of truth) + generated SVG + preview PNG.
  - FORTRAN (Appendix D) → fenced code block, verbatim.
- Crops: bounds detected from the table's own gridlines, not eyeballed.
- Derived artifacts regenerate from JSON via `tools/digitize.py`; never hand-edit generated files.

## Issues found so far (these drive the validation system)

- **Misattributed labels:** B1/B1/B2 belonged to FIG 3.4(a) but were swept into the (b) crop.
- **Crops clipping content:** table columns / figure captions cut off when bounds were guessed.
- **Label/line overlap** in generated SVGs — fixed with a white text halo + radial node-label
  placement + centered cell labels.
- **Faint text** — fixed with darker fills and a real TrueType font in the previews.
- **Silent "corrections":** a transcription swapped subscripts in Eq. (2.17) to the order the
  math expects, and dropped the tildes in Eq. (3.2). Every word was right; the symbols were not.
- **Estimated proportions:** every sample model's height was 20% to 41% short of the scan until it
  was measured from the pixel image. Topology (node counts, labels) was right throughout.

Each of the above is a check the planned validation system should automate.

## Open questions

- ~~**Prose OCR engine:** high-quality vision (used for the sample) vs. fast local (e.g. RapidOCR).~~
  Settled in [ocr-ab.md](ocr-ab.md): a vision model (Opus tier) for the chapter pass, with
  RapidOCR kept as a possible independent second reading for validation.
- **Page-number ↔ PDF-index offset** drifts where figure pages are bound at chapter ends
  (TOC shows gaps, e.g. 91 → 116); need a per-chapter page map before each chapter pass. It
  drifts even inside Chapters I–II: +20 to p. 10, +21 from p. 11, +22 from p. 34, because the
  chapter dividers carry no page number.
- **Validation system design:** how to verify a structured model against its ground-truth crop
  programmatically.
- **Before public:** port language (later), license/IP, whether to commit the source PDF.
