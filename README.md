# Dynamic Analysis of Shear Walls and Discretely Connected Panel Structures Using a Super Finite Element Technique

**Hans-Peter Huttelmaier, Ph.D. · Concordia University, Montréal · November 1978**

This repository turns the thesis above, a 313-page scan of typewritten pages, into files you
can search and reuse: its text, equations, tables and finite-element diagrams. It keeps what
the thesis prints, typing errors included. The scan itself stays at Concordia University.

## In plain terms

Buildings made from large precast concrete panels are hard to simulate: the more detail you
model, the more equations the computer has to solve. This thesis develops a shortcut. It can
treat a whole wall panel as one reusable **"super element"**, which leaves fewer equations.

How much that helps depends on the wall (Chapter IV, pages 84 to 88, and Table 4.7 on page 101):

- **Time.** On a five-storey test wall, one version saved no time, and the other two took about
  50 and 30 per cent of the full model's time. On a second wall it took 85 to 90 per cent, and
  the thesis says the real gain there was simpler input data.
- **Accuracy.** On the five-storey wall, with floors ten times as heavy as the wall itself, the
  first 12 vibration periods came out within or very close to 1 per cent of the full model's.
  With the weight spread evenly and no heavy floors, some were 15 per cent off or more.

The thesis then uses the method to study how a 12-storey precast panel shear wall responds to
earthquakes.

## One result, redrawn

These are the four slowest ways a thin plate, clamped along its lower edge, bends back and forth
when it vibrates. The left picture is Figure 4.3 as printed in 1978. The right one is new, and is
drawn only from the numbers in the converted Table 4.2.

| Figure 4.3 in the scan (p. 106) | Redrawn from Table 4.2 (p. 95) |
|---|---|
| ![Figure 4.3 as printed: four mode shapes of a clamped plate](figures/fig-4-3.png) | ![The same four mode shapes, drawn from the numbers in Table 4.2](examples/fig-4-3-redrawn.svg) |

The line is a published solution the thesis compares itself with. The circles and triangles are
one panel element, with its mass represented in two ways. Both stay close to the line in modes 1
and 2; in modes 3 and 4 the triangles (lumped mass) drift further off. The new drawing joins the
points with straight lines, and `python tools/redraw.py` makes it again.

## Abstract (his words)

> The modularity employed by the building industry, apparent in the increased use of
> large-panel construction, invites the application of substructuring techniques in analysis
> and design. This results in an efficient and economical use of the finite element method.
>
> The aim of this research is the development of a versatile substructuring technique for
> dynamic analysis, applicable to shear wall-type structures. Intended applications are
> precast panel structures and their seismic response.
>
> First, the theoretical background for dynamic substructuring is reviewed. This is followed
> by the development of a substructuring scheme which is described as a multilevel
> super-finite element technique, based on a series of static condensations. The "panel
> element" thus derived consists of a rectangular substructure with interior nodes eliminated
> and flexible boundary node arrangement. Inertia characteristics are represented by either a
> consistent or a lumped mass matrix. A substructure stress-displacement matrix allows full
> stress recovery. The present coded version for the panel element is attached to a
> multipurpose linear analysis program (SAP4) in the form of SUBROUTINE PANEL.
>
> Applications in free vibration analysis and stress computation demonstrate the versatility
> of the scheme as well as a reduction in computational effort. Accuracy is tested with
> respect to mass representation. It is found that a homogeneous mass distribution may require
> a consistent substructure mass matrix; however, if concentrated masses exist (e.g., floor
> masses in multi-storey structures) a lumped mass representation may suffice.
>
> The seismic behaviour of a 12-storey panel structure is investigated in a parametric study,
> representing an additional application of the substructure technique. A modal analysis was
> used for this purpose. Forces in vertical joints are transmitted through discrete connectors
> located at floor levels, whereas horizontal joints are assumed as rigid and continuous.
> Response is evaluated for structural discontinuities such as monolithic storeys and missing
> panels, with emphasis on connector forces. The investigation concludes with a comparison of
> dynamic analysis and static Code loading.

## About the author

Hans-Peter Huttelmaier earned his Ph.D. in Engineering from Concordia University, Montréal,
in 1978, with research in structural and earthquake engineering — the finite-element analysis
of shear-wall and precast large-panel buildings.

## How the digitization works

This README is just the landing page — **not** the thesis. The digitized thesis lives in
`thesis/`, as **one Markdown file per chapter** (front matter, Chapters I to VI, references, notation and appendices).
The plan is to join them with `pandoc` into one PDF, DOCX, HTML or EPUB. All chapters share the
`figures/` and `elements/` assets. (`docs/conversion-sample.md` is only a proof-of-concept of
the method, not part of the thesis.) Each kind of content is handled by its own approach:

| Content | Becomes | Notes |
|---|---|---|
| Prose | Markdown text | read from the page images by a vision model, then compared with an OCR reading |
| Equations | LaTeX (inline) | compared with a second, blind reading; unclear ones also keep a PNG crop |
| Figures & tables | PNG crop (ground truth) | crop bounds detected from the table's own gridlines |
| Tables (numeric) | live Markdown table | kept *alongside* the PNG, never replacing it |
| Finite-element diagrams | structured **JSON** + generated **SVG** | geometry as numbers, measured against the scan |

The tools need Python 3.12 or newer.

The scanned thesis is not kept in the working tree. Run `python tools/fetch_scan.py` first: it downloads
the PDF from Concordia University's repository to `source/Peter-Thesis.pdf` and checks its SHA-256.
The other tools read it from there.

The tools in `tools/`:

- `fetch_scan.py` — downloads the scan and checks its SHA-256
- `digitize.py` — page rendering and cropping, and the finite-element diagrams as JSON and SVG
- `measure.py` — measures those diagrams in the scan and checks the models and crops against it
- `validate.py` — runs every check over every chapter, crop and model
- `validate_prose.py`, `validate_equations.py`, `validate_tables.py` — the checks it runs on each
  kind of content
- `build_page_map.py` — builds `source/page-map.json` from the printed page numbers read off the scan
- `montage_pagenums.py` — tiles page corners into contact sheets for reading those page numbers
- `check_toc.py` — finds each contents entry's page, to compare the headings by eye
- `ocr_ab.py` — compares prose OCR engines against hand-checked reference pages
- `compile_listing.py` — compiles the FORTRAN listing with a modern compiler and compares the result with the recorded one
- `run_listing.py`, `run_listing.f` — run the FORTRAN listing on the plates of Tables 4.1 and 4.5, with our own versions of the parts it leaves out
- `redraw.py` — draws Figure 4.3 again from the numbers in the converted Table 4.2
- `review_sheet.py` — writes one local page for a person to check the readings an agent settled, each beside its place on the scan

## Repository layout

```
super-element/
├── README.md   this landing page (not the thesis)
├── thesis/     the digitized thesis itself — one Markdown file per chapter
│   ├── 00-front-matter.md   title, abstract, acknowledgements, contents
│   ├── 01-introduction.md   Chapter I
│   └── ...                   one file per later chapter, as each is converted
├── figures/    ground-truth PNG crops of figures and tables (verification)
├── elements/   digitized finite-element models — JSON + SVG + preview PNG, generated by tools/digitize.py
├── source/     the scan (downloaded, not committed) and the page map
├── tools/      the scripts listed above
└── docs/       conversion-sample.md — worked proof-of-concept of the method
```

## Status

In progress. The chapters in `thesis/` are converted; [`ROADMAP.md`](ROADMAP.md) lists every
chapter file, and the ones not in `thesis/` yet are still to come.

Each converted chapter has been compared with the scan by `python tools/validate.py`. That means
a second machine reading agreed, or an AI model looked at the scan and settled the difference.
No person has confirmed those settled readings yet, so check the scan before you rely on a
value. Printed page 232, which holds references 65 to 73, is missing from the scan.

## License

The repository is split in two, and [`REUSE.toml`](REUSE.toml) maps every path to its license.

- **The thesis and everything derived from it** (`thesis/`, `figures/`, `elements/`, the
  content of `examples/`, the transcriptions and readings under `docs/` and `tests/`, and the
  abstract quoted above) are licensed under [CC BY 4.0](LICENSES/CC-BY-4.0.txt), by the
  author's permission. Reuse them freely, crediting Hans-Peter Huttelmaier: [`NOTICE`](NOTICE)
  gives the attribution and [`CITATION.cff`](CITATION.cff) the citation.
- **The tooling** (`tools/`, `scripts/`, the configs, the demo page's code) and the project's
  own docs are licensed under the [Apache License 2.0](LICENSE).
- **The scan is not included** and is covered by neither. It is ProQuest's digitization, hosted
  by Concordia University's [Spectrum repository](https://spectrum.library.concordia.ca/id/eprint/3069/)
  with all rights reserved; `tools/fetch_scan.py` downloads it.

The decision and its reasons are in
[`docs/decisions/0002-licensing.md`](docs/decisions/0002-licensing.md). To report a security
issue, see [`SECURITY.md`](SECURITY.md).

---

*Hans-Peter Huttelmaier, Ph.D., Concordia University, 1978.*[^sup][^grant]

[^sup]: Thesis supervisor: Prof. O. A. Pekau.
[^grant]: Supported by the National Research Council of Canada, Grant No. A8258.
