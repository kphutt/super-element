# ROADMAP

The big rocks, in order. Everything is downstream of a high-quality **Markdown master** of the
thesis; that comes first. Open work, its order and its status live in
[super-element-backlog.md](super-element-backlog.md), not here.

## First: prove the method

Validate the method end-to-end on representative pages before scaling to all 313: diagrams,
tables, equations and the prose OCR approach must all hold up. See `docs/conversion-sample.md`.

## Then: validation system

Code to verify each digitized diagram, graph, equation and page of prose against its ground
truth (the crop, or a hand-checked reference for prose) —
turning the manual issue-hunting (B1/B2 misattribution, crop clipping, label overlap, faint
text) into automated checks. Each model stays `verified: false` until it passes.

## Then: full thesis → Markdown

Convert every chapter to `thesis/NN-*.md`, chapter by chapter, preserving everything
(prose, equations → LaTeX, figures/tables → PNG + structured models, FORTRAN → code block).

| File | Content | Printed pp. |
|---|---|---|
| `00-front-matter.md` | Title, abstract, acknowledgements (+ lists, TOC) | i–xv |
| `01-introduction.md` | Ch I — Introduction | 1–10 |
| `02-equilibrium-equations.md` | Ch II — Substructuring equations | 11–33 |
| `03-panel-super-element.md` | Ch III — Development of a panel super element | 34–73 |
| `04-applications.md` | Ch IV — Applications using panel elements | 74–115 |
| `05-seismic-12-storey.md` | Ch V — Seismic behaviour, 12-storey structure | 116–220 |
| `06-summary.md` | Ch VI — Summary & concluding remarks | 221–224 |
| `07-references.md` · `08-notation.md` | References, Notation | 225–238 |
| `09…12-appendix-a–d.md` | Appendices A–C, **D = FORTRAN `SUBROUTINE PANEL`** | 239–end |

## Later

- **Original FORTRAN:** keep `SUBROUTINE PANEL` (Appendix D) verbatim; then test whether it
  builds/runs under a modern Fortran compiler — preserve the original as-is regardless.
- **Modern port:** re-implement the program in a modern language (TBD).
- **Demo apps:** interactive demos of the technique (seed: `examples/Panel-Super-Element-1978.html`).
- **Explainer page:** a public web page that explains the thesis in plain terms, in our own
  design.
- **Website:** publish the digitized thesis.

## Before public

- **License / IP:** decide how to license the tooling vs. the thesis content (third-party
  scholarly work).
- The original scan (`source/Peter-Thesis.pdf`) is the ground-truth source. The scan is not kept in the working tree; `python tools/fetch_scan.py` downloads it from Concordia's repository and checks its SHA-256.
