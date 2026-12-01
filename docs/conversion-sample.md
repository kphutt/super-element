# Sample conversion — *Peter-Thesis.pdf*

> This is a **5-page proof-of-concept** of the proposed conversion: prose → text,
> equations → LaTeX, diagrams/tables/anything-weird → PNG crop. Equations render
> as LaTeX if you view this in a Markdown viewer with math support (or after
> `pandoc` → PDF/HTML). Page references are the **printed** page numbers.

---

## Title page (printed: title)

> Decision: title page is highly stylized (centering, the © glyph). Treat as
> *prose where clean, keep layout loose*. Could also be kept as a PNG if you want
> the exact original look.

**DYNAMIC ANALYSIS OF SHEAR WALLS AND DISCRETELY CONNECTED PANEL STRUCTURES USING A SUPER FINITE ELEMENT TECHNIQUE**

Hans-Peter Huttelmaier

A Thesis\
in\
The Faculty\
of\
Engineering

Presented in Partial Fulfillment of the Requirements\
for the degree of Doctor of Philosophy at\
Concordia University\
Montréal, Québec, Canada

November 1978

© Hans-Peter Huttelmaier

---

## Chapter divider (printed: Ch. III opener)

# CHAPTER III
## DEVELOPMENT OF A PANEL SUPER ELEMENT

> Decision: chapter dividers become Markdown headings — clean, and they give you
> a real table of contents for free when converted to PDF/HTML.

---

## Pure prose (printed p. 10)

In Chapter V a large-panel precast structure consisting of 12 storeys is
investigated for earthquake loading using elastic response spectrum analysis.
Horizontal joints are assumed continuous, whereas discrete connectors exist in
vertical joints at floor levels. Overall structural response with emphasis on
connector forces is evaluated for

(1) Uniformly distributed stiffness and inertia properties, and

(2) Structural discontinuities over the height of the structure. This includes
rigid or monolithic storeys, missing panels and non-uniform floor mass
distribution.

The results obtained from a parametric investigation of this structure are
summarized in Section 5.5.

Chapter VI contains a brief summary of this study, together with concluding
remarks.

> Decision: this is the "happy path" — typewritten prose transcribes cleanly.
> The scan numbers its list items "(1)" and "(2)". Markdown list syntax can't print that
> marker (it would render "1." and "2."), so the items stay as plain paragraphs that keep
> the printed marker.

---

## Prose + numbered equations (printed p. 38)

number of degrees of freedom to be eliminated.

A congruence transformation or a reduction procedure implies a numerical
algorithm for the evaluation of Eqs.(2.16) and (2.17). In this study two
algorithms are compared, which may be termed "block elimination", and "step
elimination". In a block elimination a Cholesky decomposition is applied [19],
whereas the step elimination is based on an algorithm presented by Wilson [37]
and extended in this study to include mass effects.

### 3.2.1 Block Elimination

To demonstrate the operations necessary in this procedure, reduced stiffness and
mass matrices are restated from Eqs. (2.16) and (2.17):

$$[\bar{K}] = [K_{11}] - [K_{12}][K_{22}]^{-1}[K_{21}] \tag{2.16}$$

and

$$[\bar{M}] = [M_{11}] - [M_{12}][K_{22}]^{-1}[K_{21}] - [K_{12}][K_{22}]^{-1}[M_{21}] + [K_{21}][K_{22}]^{-1}[M_{22}][K_{22}]^{-1}[K_{12}] \tag{2.17}$$

Evaluation of the two equations is initiated by Cholesky decomposition of
submatrix $[K_{22}]$

$$[K_{22}] = [\tilde{L}][\tilde{L}]^{T} \tag{3.2}$$

> Transcribed as printed: the last term of Eq. (2.17) reads $[K_{21}] \ldots [K_{12}]$ in the
> scan, both here and where the equation first appears (printed p. 20). An earlier draft of
> this sample silently swapped it to $[K_{12}] \ldots [K_{21}]$. A faithful copy keeps what the
> thesis prints; any comment on the math belongs in a note, never in the transcription.

> Decision: the matrix equations transcribe to clean LaTeX (overbars, subscripts,
> inverses, transposes all survive). This is the format's strongest argument —
> equations become real, searchable, re-typesettable math, not pictures. For
> *gnarlier* equations later (hand-annotated, ambiguous), the fallback is a PNG
> crop, per your rule.

---

## Engineering diagram (printed p. 68) — PNG **plus** structured digitization

**Ground-truth PNG** (300 DPI, for verification — keep this):

![FIG. 3.4 — Coupling in level three (Example 1); (a) level one and level two elements, and (b) level three elements](../figures/fig-3-4.png)

*FIG. 3.4  COUPLING IN LEVEL THREE (EXAMPLE 1); (a) LEVEL ONE AND LEVEL TWO ELEMENTS, AND (b) LEVEL THREE ELEMENTS*

**Digitized — part (a): the three element-type primitives** (`(2)`, `(100)`, `(210)`,
each width `XL`; `(2)` and `(100)` are `B1` tall; `(210)` is about three times that, and its
`B2` dimension spans only from the top edge to the dashed line):

| `(2)` | `(100)` | `(210)` |
|---|---|---|
| ![t2](../elements/fig-3-4-a-type-2.preview.png) | ![t100](../elements/fig-3-4-a-type-100.preview.png) | ![t210](../elements/fig-3-4-a-type-210.preview.png) |

Data: [`type-2`](../elements/fig-3-4-a-type-2.json) · [`type-100`](../elements/fig-3-4-a-type-100.json) ·
[`type-210`](../elements/fig-3-4-a-type-210.json) (each with `.svg` alongside).

**Digitized — part (b): the assembled coupled element** — nodes, regions, coupling as data:

![digitized fig 3.4(b)](../elements/fig-3-4-b.preview.png)

- **Data (generated from its model in `tools/digitize.py`):** [`fig-3-4-b.json`](../elements/fig-3-4-b.json) — 9 numbered
  nodes with coordinates measured from the scan, the three sub-element regions `(2)/(100)/(210)`, and the
  coupling values `NCOPL(1)=1`, `NCOPL(2)=2`. This is what a simulation ingests.
- **Vector view:** [`fig-3-4-b.svg`](../elements/fig-3-4-b.svg) — generated from the same model as the JSON,
  so it can't drift from the data. Renders in any browser / HTML / PDF output.
- The preview PNG above is just a viewable thumbnail of that SVG.

> Decision: a diagram for a *simulation* isn't really a picture — it's a mesh + boundary
> conditions. So we keep the PNG as ground truth **and** lift the content into structured
> JSON (AI- and solver-ready), with an SVG view auto-generated from the same model. The JSON carries
> `verified: false` until the geometry is checked against the PNG. All four FIG. 3.4 models
> are now `verified: true`: their geometry was measured from the scan and overlaid on it.

---

## Table (printed p. 97) — full PNG **plus** a live numeric table

The table contains element sketches in the "Panel Element Type" column, so the
faithful PNG comes first (picture and context fully preserved), with a live
numeric table beneath it for searchable values. You get both; nothing is lost.

> Note: crop boundaries are detected from the table's own gridlines (not guessed),
> so the crop ends cleanly on the table's outer border. A table is always kept
> **whole** — one shared header governs all its body rows, so we never split it into
> per-group pieces that would leave later rows headerless. TABLE 4.4 fits on one page
> with two element groups; a table that spanned pages would be stitched into one image.

![TABLE 4.4 - Frequencies and mode shapes compared to Ref. [41]](../figures/table-4-4.png)

*TABLE 4.4  FREQUENCIES AND MODE SHAPES COMPARED TO REF. [41] - CANTILEVER PLATE AND DIFFERENT PANEL ELEMENTS*

The full table as searchable values. The "Panel Element Type" column now carries a
**link to the digitized element model** (JSON + SVG) instead of a dropped sketch — so the
sketch becomes machine-readable data, not just a picture, while the PNG above stays as
ground truth. Element-type label repeated per row so every row is self-describing:

| Panel Element Type | Mode | Consistent Mass ε_F | Consistent Mass ε_S | Lumped Mass CASE A ε_F | Lumped Mass CASE A ε_S |
|---|---|---|---|---|---|
| (100,101/2) — [data](../elements/elem-100-101-2.json) · [svg](../elements/elem-100-101-2.svg) | 1 | 0.10 | 0.002 | 7.5 | 0.007 |
| (100,101/2) | 2 | -0.30 | 0.003 | 35.0 | 0.018 |
| (100,101/2) | 3 | -2.8 | 0.022 | 19.6 | 0.239 |
| (100,101/2) | 4 | -0.40 | 0.020 | 39.7 | 0.126 |
| (3,100,110,110/1,2,2) — [data](../elements/elem-3-100-110-110-1-2-2.json) · [svg](../elements/elem-3-100-110-110-1-2-2.svg) | 1 | 0.20 | 0.001 | 8.1 | 0.006 |
| (3,100,110,110/1,2,2) | 2 | -0.20 | 0.004 | 35.2 | 0.027 |
| (3,100,110,110/1,2,2) | 3 | -2.8 | 0.018 | 21.7 | 0.222 |
| (3,100,110,110/1,2,2) | 4 | -2.7 | 0.022 | 38.3 | 0.147 |

Digitized element sketches (vector views auto-generated from the models in `tools/digitize.py`):

| `(100,101/2)` | `(3,100,110,110/1,2,2)` |
|---|---|
| ![e1](../elements/elem-100-101-2.preview.png) | ![e2](../elements/elem-3-100-110-110-1-2-2.preview.png) |

> **Policy I'd apply across the thesis:** keep each table **whole** and provide all three
> layers — the faithful **PNG** (ground truth, never chopped), one live **numeric table**
> under its shared header, and a **structured model** (JSON + generated SVG) for each
> element sketch so the geometry is solver/AI-ready instead of trapped in pixels. We never
> split a table so rows lose their header, and we don't cram sketches into cells. Each
> digitized model carries `verified: false` until checked against the PNG. Both TABLE 4.4
> models are now `verified: true`: their geometry was measured from the scan and overlaid on it.

---

### What this sample is meant to prove

- **Prose** transcribes well but not perfectly: every word on p. 10 and p. 38 was right,
  yet a strict hand check still found 4 and 8 wrong characters (see the fidelity check below).
- **Equations** become real LaTeX (p. 38) — searchable, re-typesettable. They are also where
  the worst errors hid: a swapped pair of subscripts and two missing tildes.
- **Diagrams** keep both: ground-truth PNG **and** a structured model (JSON + generated
  SVG) for the FE content — solver/AI-ready, not trapped in pixels (FIG 3.4).
- **Tables** keep three layers: faithful PNG, live numeric table, and a digitized model
  per element sketch (TABLE 4.4).
- **Structured FE models** are defined in `tools/digitize.py`, which generates their JSON, SVG
  view and preview in `elements/`; each is flagged `verified: false` until checked.
- The whole thing is one plain-text master → `pandoc` to PDF / DOCX / HTML / EPUB.

---

## Fidelity check against the scan

Each sample page was rendered from `source/Peter-Thesis.pdf` (fetched with `python tools/fetch_scan.py`) at 300 DPI with PyMuPDF and
compared with this file, one content type at a time. Diagram geometry was measured in the
pixel image (line centres and node-dot centroids), written into `tools/digitize.py`,
regenerated, and then drawn over the scan to confirm every line and node lands on the scanned
one. One unit is the spacing of the nodes along each element's bottom edge, and values are
rounded to the nearest 0.05; `tools/digitize.py` states the rule exactly. The sample's first
estimates of each model's height were 20% to 41% short of the measured height.

### Where the sample pages are in the PDF

| Sample | Printed page | PDF page (0-based index) |
|---|---|---|
| Title page | none | 0 |
| Chapter III divider | none | 55 |
| Pure prose | 10 | 30 |
| Prose and equations | 38 | 60 |
| FIG. 3.4 | 68 | 90 |
| TABLE 4.4 | 97 | 120 |

Eq. (2.17) first appears on printed p. 20, PDF index 41.

### Prose error counts

Counted as character edits between the scan and the text as it renders, so a Markdown list
marker counts as what it prints. Punctuation, subscripts, accents and symbols all count.
Whitespace does not: typewriter double spaces and line breaks are layout, not content.
Equations count too, read as linear text.

| Page | Characters checked | Wrong characters | In words | In punctuation and markup | In equations |
|---|---|---|---|---|---|
| p. 10 | 756 | **4** | 0 | 4 | none on page |
| p. 38 | 917 | **8** | 0 | 2 | 6 |

Every error is listed below and is now fixed, so both pages now count 0. The scan reading is
one careful hand reading, not two independent ones.

Normalized on purpose, not counted: a hyphen at a line end is joined into its word
("consist-ing" on p. 10, "de-composition" on p. 38), sentence double spaces collapse, and the
underlined heading "3.2.1 Block Elimination" becomes a Markdown heading.

### Issues found

All of these are fixed in this file, in `elements/`, or in `tools/digitize.py`.

| # | Page | Type | Where | What was wrong | What the scan shows |
|---|---|---|---|---|---|
| 1 | p. 10 | Prose | List items | Markdown list rendered the markers as "1." and "2." (4 characters) | "(1)" and "(2)" |
| 2 | p. 38 | Prose | Second paragraph | "Eqs. (2.16)", with a space (1 character) | "Eqs.(2.16)", no space |
| 3 | p. 38 | Prose | Before Eq. (3.2) | A colon after "submatrix [K22]" (1 character) | No colon |
| 4 | p. 38 | Equation | Eq. (2.17), last term | $[K_{12}] \ldots [K_{21}]$: the subscripts were swapped to the mathematically expected order (4 characters) | $[K_{21}] \ldots [K_{12}]$, also so on p. 20 |
| 5 | p. 38 | Equation | Eq. (3.2) | $[L][L]^T$, tildes missing (2 characters) | $[\tilde{L}][\tilde{L}]^T$ |
| 6 | Title | Layout | Two centred blocks | Separate lines ran together into one line when rendered | One phrase per line |
| 7 | p. 68 | Diagram | FIG. 3.4(a), (2) and (100) | Height 0.8 against width 4 | Height 1.0 against width 4 |
| 8 | p. 68 | Diagram | FIG. 3.4(a), (210) | Height 2.0 against width 4 | Height 3.05, dashed line at 1.5 |
| 9 | p. 68 | Diagram | FIG. 3.4(a), (210) | B2 labelled as the whole height | B2 spans the top edge to the dashed line only |
| 10 | p. 68 | Diagram | FIG. 3.4(a) | XL, B1 and B2 drawn as floating labels | Dimension lines with arrows |
| 11 | p. 68 | Diagram | FIG. 3.4(b) | Height 3 against width 4; (2) and (100) bands 0.5 each; nodes 6 and 9 at 2.0 | Height 5.1; bands 1.0 each; nodes 6 and 9 at 3.1 |
| 12 | p. 68 | Diagram | FIG. 3.4(b) | x/y axis sign missing | An x/y axis sign with its corner at (6.05, -0.05) and arms about 1 unit long |
| 13 | p. 97 | Table | Type code, in the table, the JSON and the preview | "(100, 101/2)", with a space | "(100,101/2)" |
| 14 | p. 97 | Table | Column header | "Lumped Mass (Case A)" | "Lumped Mass CASE A" |
| 15 | p. 97 | Table | Caption | An em dash after "REF. [41]" | A hyphen |
| 16 | p. 97 | Diagram | (100,101/2) sketch | 2 x 3 box; band line at 2.4; side nodes at 1.2 | 2 x 4.05 box; band line at 2.75; side nodes at 1.45 |
| 17 | p. 97 | Diagram | (100,101/2) sketch | Open circle modelled as a centroid at the box centre | Open circle off centre, at about (0.65, 1.35); its meaning is not given on the page |
| 18 | p. 97 | Diagram | (3,100,110,110/1,2,2) sketch | 4 x 5 box; band lines at 3.5 and 4.25; side nodes at 1.75 | 4 x 8 box; band lines at 5.25 and 6.6; side nodes at 2.65 |

Checked and already right: both crops hold the whole figure or table with its caption and
outer border; all 32 numbers in TABLE 4.4 match; the node counts, node numbers, region labels
and NCOPL values in every model match; the FIG. 3.4 caption, the Chapter III divider and the
title page text match.

### Representation choices, not errors

- The scan draws the XL dimension once, above (2). Each split-out primitive repeats it, and
  dimension lines sit at a fixed offset beside the element rather than at the scan's offset.
- The TABLE 4.4 sketches carry no node numbers in the scan; the model ids are our own.

### Model status

All six models in `elements/` are now `verified: true`. Each was measured from the scan and
then overlaid on it: `fig-3-4-a-type-2`, `fig-3-4-a-type-100`, `fig-3-4-a-type-210`,
`fig-3-4-b`, `elem-100-101-2` and `elem-3-100-110-110-1-2-2`.
