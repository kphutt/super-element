<!-- backlog-format: 4 -->
# super-element archive

Closed work, newest first. Open work is in [super-element-backlog.md](super-element-backlog.md). Written only by the backlog step.

| # | Closed | Item | What wrapped up | Shipped in | Release |
|---|---|---|---|---|---|
| <a id="se-4"></a>SE-4 | 2026-11-29 | Convert the chapters into `thesis/NN-*.md` | Split into one row per chapter, SE-40 to SE-49, in the order of the table in `ROADMAP.md`. | `ROADMAP.md`; the rows SE-40 to SE-49 in the backlog | |
| <a id="se-23"></a>SE-23 | 2026-11-29 | Rewrite the archive evidence | Every archive evidence cell names the file, section or command that shows the row done. | this archive: every evidence cell cites files, not PRs | |
| <a id="se-16"></a>SE-16 | 2026-11-29 | License decision record and files | The licenses (Apache-2.0 for the tooling, CC BY 4.0 for the thesis-derived content, scan not redistributed) are recorded and the license files exist. | `docs/decisions/0002-licensing.md` | |
| <a id="se-31"></a>SE-31 | 2026-11-29 | Add a rule for unnumbered pages | The cover and the dividers are page-marked and checked. | `tools/validate.py`; `docs/design/thesis-digitization/validation.md` § Proof for SE-31: pages with no printed number | |
| <a id="se-30"></a>SE-30 | 2026-11-29 | Leave pipe tables and image links out of the prose comparison | Pages with a table or figure no longer fail the prose check as a false alarm. | `tools/validate_prose.py`; `docs/design/thesis-digitization/validation.md` § Proof for SE-30: tables and figures in the prose check | |
| <a id="se-5"></a>SE-5 | 2026-11-29 | Design the validation system | One command, `python tools/validate.py`, checks diagrams, prose, equations and tables against the scan. | `tools/validate.py`; `docs/design/thesis-digitization/validation.md` § Proof for phase 4 | |
| <a id="se-25"></a>SE-25 | 2026-11-29 | Read inline formulas a second time in the prose check | The prose check reads inline formulas a second time, so a subscript and superscript swap is caught. | `tools/validate_prose.py`; `docs/design/thesis-digitization/validation.md` § Proof for phase 3 | |
| <a id="se-28"></a>SE-28 | 2026-11-29 | Run the measure and prose self-tests in the pre-commit gate | The pre-commit gate runs the self-tests of the measure and prose checks. | `.pre-commit-config.yaml` | |
| <a id="se-9"></a>SE-9 | 2026-11-29 | Decide the open dependency updates | The numpy bump was applied; the PyMuPDF 2.1 bump was closed unmerged, because its new dependencies are not in the hash-pinned requirements file (SE-24 asks whether a 2.x upgrade is worth it). | `tools/requirements.txt` | |
| <a id="se-7"></a>SE-7 | 2026-11-29 | Explainer page | The explainer page is live at https://explainables.kphutt.com/super-element/, built from our own text and a link to the university record, with no thesis scans or excerpts. | https://explainables.kphutt.com/super-element/; the notes file's "How to check the explainer page" bullet | |
| <a id="se-17"></a>SE-17 | 2026-11-29 | Prepare the cleaned tree for the public release | The tree has a verify workflow, a repository settings script and public-repository wording in `AGENTS.md`. | `.github/workflows/verify.yml`; `scripts/apply_repo_settings.py` | |
| <a id="se-12"></a>SE-12 | 2026-11-29 | Cross-check the section-level table of contents against the page map | Every section-level table of contents entry was compared with the page map; the result and the disagreements are in `docs/page-map.md`. | `docs/page-map.md` § Cross-check against the table of contents | |
| <a id="se-11"></a>SE-11 | 2026-11-29 | Check printed p. 232 against the university copy | The university's PDF is byte-identical to the scan, so p. 232 is missing there too; the finding is in the notes file. | the notes file's "Page 232 is missing from the university's copy too" bullet | |
| <a id="se-13"></a>SE-13 | 2026-11-29 | Make the page-map self-check use pairs | The self-check lists its cases as (tag, case) pairs. | `tools/build_page_map.py` | |
| <a id="se-14"></a>SE-14 | 2026-11-29 | Fix the front-matter page range in the roadmap | `ROADMAP.md` gives the front matter as i to xv. | `ROADMAP.md` | |
| <a id="se-8"></a>SE-8 | 2026-11-29 | Settle license and IP before anything goes public | Split into SE-16 to SE-19 after the maintainer decided the licenses. | `docs/decisions/0002-licensing.md` | |
| <a id="se-2"></a>SE-2 | 2026-11-29 | Choose the prose OCR approach | A vision model and RapidOCR were compared on five reference pages; the vision model won and the choice is in the notes file. | `docs/design/thesis-digitization/ocr-ab.md` | |
| <a id="se-3"></a>SE-3 | 2026-11-29 | Build a per-chapter page map | The page map covers every section of the scan, as `docs/page-map.md` and `source/page-map.json`. | `docs/page-map.md`; `source/page-map.json`; `tools/build_page_map.py` | |
| <a id="se-1"></a>SE-1 | 2026-11-29 | Finish the proof of concept | The five sample pages were re-checked against the scan and the remaining fidelity issues were listed; the prose error count for printed p. 10 and p. 38 was recorded in `docs/conversion-sample.md`. | `docs/conversion-sample.md` | |
