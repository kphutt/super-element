# 0002 — Licensing: Apache-2.0 for the tooling, CC BY 4.0 for the thesis

**Status:** Accepted (2026-11-29)

2026-11-29 — License the tooling under Apache-2.0 and the thesis-derived content under CC BY 4.0,
by the author's permission, and do not redistribute the scan — data: the author's permission,
given to the maintainer on 2026-11-29; the scan's rights from its Spectrum record. Judgment call
on the license choice itself.

## Context

The repository holds two kinds of material with different owners.

- **The thesis.** Hans-Peter Huttelmaier wrote *Dynamic Analysis of Shear Walls and Discretely
  Connected Panel Structures Using a Super Finite Element Technique*, his Ph.D. thesis at
  Concordia University, Montréal, in 1978. Its title page reads "© Hans-Peter Huttelmaier": he
  holds the copyright. Everything here that reproduces its text, equations, tables, figures or
  finite-element models is derived from his work and needs his permission to publish.
- **The tooling.** The scripts, checks, configs and the project's own documentation were written
  for this project. They are the project's to license.

A third thing sits outside both: **the scan**. The PDF the tools read is ProQuest's 2008
digitization of the thesis, hosted by Concordia University's Spectrum repository
(https://spectrum.library.concordia.ca/id/eprint/3069/). Spectrum states that all items in it are
protected by copyright, with all rights reserved, and that their use is governed by its terms of
access. The author's permission covers his work, not the scan file as ProQuest made it.

The repository is to be made public, and making it public is one-way.

## Decision

**The tooling is licensed under the Apache License 2.0.** That is the default for every file. It
adds an explicit patent grant over a shorter permissive license, which matters for code a later
port may build on.

**The thesis-derived content is licensed under Creative Commons Attribution 4.0 International
(CC BY 4.0), crediting Hans-Peter Huttelmaier.** Anyone may share and adapt it, for any purpose,
as long as they credit him. These paths carry the thesis content under CC BY 4.0; the two rows
marked `Apache-2.0 AND CC-BY-4.0` also contain the project's own text or code, which is
Apache-2.0:

| Path | License | What it is |
|---|---|---|
| `thesis/**` | `CC-BY-4.0` | the digitized thesis, the master |
| `figures/**` | `CC-BY-4.0` | ground-truth crops of the thesis's figures and tables |
| `elements/**` | `CC-BY-4.0` | the finite-element models lifted from its figures, and the SVG and preview images generated from them |
| `examples/**` | `Apache-2.0 AND CC-BY-4.0` | the demo page: its content comes from the thesis, and its roughly 375 lines of JavaScript are the project's own |
| `docs/conversion-sample.md` | `CC-BY-4.0` | the proof-of-concept, which transcribes thesis pages |
| `docs/design/thesis-digitization/ocr-ab/reference/**` | `CC-BY-4.0` | hand-checked transcriptions of five pages |
| `docs/design/thesis-digitization/ocr-ab/rapidocr/*.md` | `CC-BY-4.0` | OCR readings of the same pages |
| `docs/design/thesis-digitization/ocr-ab/vision-opus/**`, `.../vision-sonnet/**` | `CC-BY-4.0` | vision-model readings of the same pages |
| `tests/**.md`, `tests/**.json` | `CC-BY-4.0` | the check fixtures: thesis pages, their second readings, ledgers and planted copies |
| `source/page-map.json` | `CC-BY-4.0` | the thesis's own section titles and page numbering, read off the scan |
| `README.md` | `Apache-2.0 AND CC-BY-4.0` | the thesis abstract, quoted word for word; the rest of the README is the project's own text |

Everything else is Apache-2.0: `tools/`, `scripts/`, the configs (`.github/`,
`.pre-commit-config.yaml`, `.gitleaks.toml` and the like), and the project's own documentation
(`AGENTS.md`, `ROADMAP.md`, `docs/decisions/`, the design docs and prompts under
`docs/design/`, `docs/page-map.md`). `tests/` holds only fixture data today; test code added
there later is Apache-2.0 unless it matches a path above. A short quotation of the thesis inside
an Apache-2.0 file stays the author's work under CC BY 4.0, credited through `NOTICE`.

The mapping is machine-readable in [`REUSE.toml`](../../REUSE.toml), in the format of the REUSE
specification (https://reuse.software/), with the full texts in `LICENSES/`. `LICENSE` at the
root repeats the Apache-2.0 text so that GitHub and package tools detect it. Adding thesis
content under a new path means adding the path to `REUSE.toml` in the same change.

**The scan is not redistributed.** It is never committed (`source/Peter-Thesis.pdf` is
gitignored). `tools/fetch_scan.py` downloads it from Spectrum and checks its SHA-256. Neither
license in this repository covers it.

**The permission.** The author gave his permission in person, orally, to the maintainer on
2026-11-29, to publish the digitized thesis openly under CC BY 4.0. A written confirmation was
requested earlier the same day and may follow; the maintainer keeps any correspondence
privately.

## Consequences

- **CC BY 4.0 cannot be withdrawn once the content is published.** The license is irrevocable:
  anyone who received the content under it keeps those rights, even if the repository later
  changes license or is taken down. Publishing it is one-way.
- Anyone reusing the thesis content must credit the author. `NOTICE` and `CITATION.cff` give the
  attribution and the citation to use.
- The scan stays out of the repository, so a clone needs the network once, and the checks depend
  on Spectrum keeping the file at its URL. A replaced file fails the SHA-256 check loudly rather
  than silently changing the ground truth.
- Apache-2.0 and CC BY 4.0 are both permissive, so the two parts can be reused together; only
  the attribution duties differ.
