# super-element — contributor & AI-agent guide

## What this is

`super-element` preserves and digitizes the 1978 doctoral thesis of **Hans-Peter Huttelmaier**
— *Dynamic Analysis of Shear Walls and Discretely Connected Panel Structures Using a Super
Finite Element Technique* (Concordia University) — turning a 313-page scanned, typewritten
document into a faithful, structured, machine-readable form. The **Markdown master is the
foundation**; a modern code port and demo apps are downstream of it.

## Structure

```
source/      the original scanned thesis PDF (ground-truth source; not committed, run `python tools/fetch_scan.py` first)
thesis/      the digitized thesis — one Markdown file per chapter (the master)
figures/     ground-truth PNG crops of figures and tables (verification)
elements/    structured finite-element models — JSON + SVG + preview, all generated from the models in tools/digitize.py
tools/       digitize.py and friends — the digitization tooling; fetch_scan.py downloads the scan (pip install --require-hashes -r tools/requirements.txt)
docs/        conversion-sample.md (method proof-of-concept) + fortran-listing.md (compiling and running Appendix D) + decisions/ + design/
tests/       fixtures for the validation checks (tests/prose/, tests/equations/, tests/tables/, tests/listing/: each check's readings, ledger and planted errors; tests/diagrams/: planted errors for the models and crops; tests/self/: runs each tool's self-test under pytest, for the mutation check)
examples/    demo artifacts: fig-4-3-redrawn.svg, generated from Table 4.2 by tools/redraw.py, and Panel-Super-Element-1978.html
```

## Conventions

- **Public repo.** Everything committed here is public: no secrets, local paths or personal
  data in files, commit messages or PR text. The scan is not kept in the repository, so never
  commit it (`source/Peter-Thesis.pdf` is gitignored).
- **Preserve everything, faithfully:** prose → Markdown; equations → inline LaTeX (ambiguous
  ones → PNG crop); figures/tables → PNG ground truth (+ live numeric tables, + structured FE
  models); code → fenced code blocks (the original FORTRAN kept **verbatim**).
- **The program listing:** each sideways page of Appendix D holds two code blocks and nothing
  else, opened ```` ```fortran 265L ```` and ```` ```fortran 265R ```` after its two half pages,
  with every character in its printed column. Its slips stay as printed. Pages 258, 259, 261 and
  262 of Appendix C, marked `printout` in `source/page-map.json`, hold one block each, opened
  ```` ```text 258 ````, beside the image link, which also shows what was drawn by hand. Any
  other code block fails `tools/validate.py`.
- **Page markers:** each printed page of a chapter file starts with `<!-- page N -->` (the
  printed number, or a lower-case roman numeral in the front matter), which
  `tools/validate_prose.py` uses to compare the file with the scan page by page. A page with
  no printed number (the cover and the 16 dividers, `kind` `cover` or `divider` in
  `source/page-map.json`) starts with `<!-- page idx N -->`, N its PDF index there, and holds
  just what it prints, such as `CHAPTER I` and `INTRODUCTION`. Every page of a chapter's
  section is marked, in page map order.
- **Underlined words:** in running text they are bold (`**Vol.4**`); an underlined heading is a
  Markdown heading. The prose check ignores bold, so compare the bold words with the scan by eye.
- **Equations and tables, for the checks:** a displayed equation is `$$...$$` with its printed
  number as `\tag{2.16}` (an equation restated later keeps its first number and must print the
  same), and a matrix row that starts with a bracket is braced, `\\ {[K_{21}]}`;
  a numeric table is a caption paragraph starting `TABLE 4.4` (or, where the
  scan prints it so, `Table 5.3` and two spaces), then a pipe table whose
  header has one cell per printed column, repeating a spanning heading's words in each column
  it spans. A table with no number column takes the same shape and is checked by its words: a
spanning heading's words, which open each cell it spans (alone or before a sub-heading),
count once, an image link in a cell prints nothing, and a
box around each element sketch goes in `SKETCH_REGIONS` in `tools/validate_tables.py`, in the
reading's pixels; a table printed sideways is read with `read <crop> --rotate 90`.
`tools/validate_equations.py` and `tools/validate_tables.py` rely on both. A figure
  is an image link to its crop in `figures/`, then its caption (`FIG. 3.4 ...`) as plain prose.
  The prose check leaves each table (caption and pipe rows) and each image link out, using the
  crop's place on the page from `CROPS` in `tools/measure.py`, so a table or figure needs its
  crop there, on the same page as its marker. A table is never shown by an image link to its
  crop, and every table crop on a page needs its caption and pipe table there. A model-drawing
  link on a table page goes in the table's label cell after ` — `, such as
  `(1,2) — [data](x.json) · [svg](x.svg)`: the prose check leaves the whole pipe table out,
  link included, and the table check drops everything after ` — `. Never put previews in a
  second table of their own: with no `TABLE` caption it fails the prose check (`table-caption`).
  A link outside the label cell is not covered; its text would be compared as a word.
- **Lists of tables and figures (front matter only):** a heading `## LIST OF TABLES` or
  `## LIST OF FIGURES`, then on each page one pipe table headed exactly as printed (`| NUMBER |
  DESCRIPTION | PAGE |` for tables, `| FIGURE | DESCRIPTION | PAGE |` for figures), one row per entry: `| 3.4 | Coupling in Level Four
  ... | 63 |`, the description joined into one cell, a broken word joined, no leader dots. The
  section runs to the next heading or `<!-- page idx N -->` marker and holds nothing else. No
  row starts with `TABLE` or `FIG.`, so the caption rules never see it. The prose check compares
  the cells with the scan, and `tools/validate.py` checks each entry's number and page against
  the page map, the crops and the real captions. A list table outside such a section, text in
  the section outside its table, a malformed row or a number listed twice fails.
- **Ground truth is sacred:** every figure/table keeps its PNG crop; each digitized model
  carries `verified: false` until checked against that crop.
- **Derived artifacts regenerate from source:** the models (`MODELS` in `tools/digitize.py`)
  are the source; `elements/*.json`, `*.svg` and `*.preview.png` are generated from them by
  running `python tools/digitize.py`. Never hand-edit a generated file: `python
  tools/measure.py --check` fails one that no longer matches its model.
- **The checks must pass, locally and in CI.** They are this repo's mechanical gate — see below.
  So must `python tools/validate.py`, which needs the scan and runs on every chapter PR.
- The runtime/port language is not chosen yet; add the language-appropriate checks to
  `.pre-commit-config.yaml` when one is.

## Checks — they run on your machine and in CI

The gate is [`.pre-commit-config.yaml`](.pre-commit-config.yaml), in two stages. It runs locally
on the machine making the change, and again on every pull request and push to `main` in
[`.github/workflows/verify.yml`](.github/workflows/verify.yml), which runs the same hooks through
`pre-commit` itself, so the two cannot drift. Change a check in the config and CI follows.

| Stage | What runs | Why there |
|---|---|---|
| **commit** | `gitleaks` over the **staged diff** | Catches a secret before it is even committed. |
| **push** | `gitleaks` over the **full git history** | Catches anything the commit stage never saw — a `--no-verify` bypass, or a clone whose hooks were never installed. CI checks out the full history for the same scan. |
| **commit** and **push** | `scripts/check_backlog.py` over the three backlog files | A malformed backlog table fails before it is committed or pushed. |
| **commit** and **push** | the `--self-test` of `tools/measure.py`, `validate_prose.py`, `validate_equations.py`, `validate_tables.py`, `validate_listing.py`, `validate.py` and `review_sheet.py` | Each tool's fail-closed guards, on synthetic inputs, with no scan; about a second each, and about ten for `validate_listing.py`. |
| **commit** and **push** | `tools/compile_listing.py --self-test` | The guards of the tool that compiles the FORTRAN listing, with the compiler stubbed, and that its list of changes still fits `thesis/12-appendix-d.md`. |
| **commit** and **push** | `tools/run_listing.py --self-test` | The guards of the tool that runs the listing, with the compiler and the program stubbed, and that its changes and input cards still fit the thesis files. |
| **commit** and **push** | `tools/redraw.py --self-test`, then `--check` | The drawing in `examples/` is what Table 4.2's numbers in the master give, so a changed number without a new drawing fails. |
| **commit** and **push** | the `--self-test` of `scripts/apply_repo_settings.py` | The settings script's guards, with `gh` stubbed, so a broken script fails here, not on the new repository. |

### The validation command: every chapter PR runs it

The full check needs the scan, so it is not a hook. Any PR that touches `thesis/`, `figures/`,
`elements/`, their readings or ledgers, or a `tools/validate*.py` or `tools/measure.py` runs it
with the scan in place, and quotes its last line in the PR body:

```sh
python tools/fetch_scan.py      # once per clone
python tools/validate.py        # must print `clean` and exit 0
```

It checks every chapter file `ROADMAP.md` lists against the page map, with every page present,
and its prose, equations, tables and program listing against the committed second readings and ledgers, plus
every crop and model against the scan. A chapter not written yet is listed as `PENDING`;
`thesis/00-front-matter.md` is `LEGACY`, pinned to its bytes, until the PR that converts it
removes its entry from `LEGACY` in `tools/validate.py`. A chapter file needs its readings under
`thesis/readings/` and its ledgers under `thesis/ledger/` (the layout is in
`docs/design/thesis-digitization/validation.md`, Proof for phase 4). `python tools/validate.py
fixtures` shows the check failing on broken copies and passing on the verified ones.

The same command also runs on GitHub, in `.github/workflows/full-check.yml`, started by hand. Use
it when you would rather not run the check on your machine; the run's page is then the proof to
quote. `ref` takes a branch or a full commit hash:

```sh
gh workflow run full-check.yml -f ref=<branch or commit>
```

### The compile and run check: GitHub runs it on the listing

`.github/workflows/compile-listing.yml` runs `python tools/compile_listing.py` on each pull request
that changes the FORTRAN listing, that tool or its recorded result. It compiles the listing with GNU
Fortran, as printed and with the changes in the tool, and fails if either result differs from
`tests/listing/compile.json`. Then `python tools/run_listing.py` runs the program on input example 1
and fails if the frequencies differ from `tests/listing/run.json`. It also runs when a file it reads
changes. A PR that changes a result on purpose updates its file and `docs/fortran-listing.md`.

### The mutation check: every PR that changes a tool with a self-test runs it

It breaks each line a branch changed in one tool, in small ways, and reports every break the
tool's self-test does not notice. It is the shared command in
[kphutt/skills](https://github.com/kphutt/skills), run on GitHub by hand from
`.github/workflows/mutation.yml`, once per changed tool, on a pushed branch:

```sh
gh workflow run mutation.yml --ref <branch> -f tool=<file in tools/, without .py>
```

The PR quotes the run and its last line. The run fails while any break is missed. Two kinds of
miss need no new test, and the PR lists them as such: a change only to the wording of a message,
and a change inside the self-test's own code, which nothing else tests. Any other miss is fixed
with a test, or shown in the PR to change nothing the tool does. Each `tests/self/test_<tool>.py`
only runs that tool's self-test (and, for `redraw`, its `--check`; for `validate_prose`,
`validate_tables` and `validate`, the fixtures that need no scan), so new cases go in the tool's
self-test.

The tools with no self-test (`digitize.py`, `fetch_scan.py` and the others the workflow does not
list) are not covered. When a change only deletes lines or edits comments, the run fails because
there is nothing to mutate; the PR quotes that line instead.
A PR whose only change to a tool is new `CROPS` entries skips this check: `python
tools/validate.py` compares each entry with the scan.

### Installing the hooks

The hooks and tools need Python 3.12 or newer: the pinned NumPy has no build for an older one.
Install the hooks **once per clone**:

```sh
pre-commit install --hook-type pre-commit --hook-type pre-push
```

**A clone where that has not run has no gate at all, and says nothing about it** — pushes simply
succeed unverified. The command is idempotent; run it again if you are unsure.

> **If your machine sets `core.hooksPath` globally, the command above is a no-op.** git then
> ignores `.git/hooks/` entirely, and that is the only place `pre-commit install` writes. On such
> a machine the checks still run — the global hook invokes this repo's `.pre-commit-config.yaml`
> directly — so they fire whether or not anyone ran the install. Tell which case you are in with
> `git rev-parse --git-path hooks`: a path **outside** this repo means the global hook is in
> charge. The install stays documented because it is the only thing that works on a clone
> **without** that setup.

To run the hooks by hand at any time:

```sh
pre-commit run --all-files                        # the commit-stage hooks
pre-commit run --hook-stage pre-push --all-files  # the full push-stage gate
```

Repository settings (squash-only merges, branch protection on `main`, secret scanning, Dependabot
alerts, private vulnerability reporting) are applied by `python scripts/apply_repo_settings.py`
(use `--dry-run` to preview; private vulnerability reporting needs a public repo, so on a private
one pass `--skip-public-only`). The
pre-merge review runs in the cloud and does not depend on the workflow file.

## Project docs

- `super-element-backlog.md` — open work, with its order and status; `super-element-archive.md`
  holds closed work and `super-element-notes.md` holds facts git can't show. IDs use the `SE-`
  prefix.
- `ROADMAP.md` — what the project covers and what may come later, with no status (that lives in the backlog).
- `docs/decisions/NNNN-*.md` — ADRs, append-only.
- `docs/design/{initiative}/brainstorm.md` — design exploration scratchpad.
- `docs/conversion-sample.md` — worked proof-of-concept of the method.

## Backlog

The three backlog files are written only by the maintainer's backlog-sync PRs, titled
`chore(backlog):`. A feature or contributor PR never edits them, whatever its title.

Every PR body ends with a `Closes:` line naming the row it finishes, such as `Closes: SE-12`, or
`Closes: none, <reason>`, such as `Closes: none, a dependency bump that finishes no row`. The merge
gate refuses a bare `Closes: none`. The squash commit body on `main` must keep that line.

A Dependabot PR's body has no `Closes:` line, and Dependabot rewrites what is pushed to its branch.
Carry each update on our own `deps/<package>-<version>` branch and PR, with the line in place before
the first review, then close the Dependabot PR with a pointer to ours.

Our PRs are the ones authored by a maintainer named here: @kphutt. Outside PRs never edit a row
and stay off the board while open.

The backlog step, run after merges as its own small PR, one sync PR open at a time:

1. `git fetch origin`, then branch from `origin/main`.
2. Open at most one sync PR a day, so one review covers the day's merges. Find the last sync, the
   newest commit titled `chore(backlog): sync to <hash>`. If its commit date in UTC is today, stop
   here. Otherwise list the PRs merged since that hash and read each one's `Closes:` line from its
   squash commit body. A PR with no `Closes:` line is a finding: say so in the sync PR body.
3. Move each closed row to the top of the archive, with the PR and the full commit hash (or, for
   rows closed before the republish, the file evidence), and drop its ID from its feature's Rows
   cell.
   A feature is done when its Done when holds and every one of its rows is closed or moved to
   another feature. Name the PR or check that shows it in the PR's "Features for review" list,
   write one line under `## Features done` in the notes file (the date, the feature name, the IDs
   of the rows it shipped (from the archive), and the same PR or check) and remove the feature's
   row from the Features table. The PR does not wait for an answer; the maintainer reopens a
   feature by saying so, and the next sync puts it back.
   Also check the explainers repository's merged PRs since the last sync. If an explainer
   release merged, update the status phrase in the notes file's explainer check bullet from the
   new "Where it stands" text, and run both commands in the notes file's "How to check the
   explainer page" bullet.
4. Mirror In progress from our own open PRs: match each by its `Closes:` line, using a script. A
   row no open PR of ours claims goes back to Ready to build.
5. Apply each `Next rows:` comment a maintainer named here posted on any merged PR since the last
   sync, going by the comment's own date and not the PR's merge date, and any older one no sync has
   applied. List the ones applied in the sync PR body. Turn accepted issues into rows, taking IDs
   from the `Next ID` line and raising it in the same commit. Add each new or split row's ID to
   exactly one feature's Rows cell. Never move a row into or out of On hold: only the maintainer
   does that.
6. Run `python scripts/check_backlog.py super-element SE`; it must print `clean`. Then scan the
   three files for local paths, personal data, tracker links and unfixed security issues.
7. Open the sync PR, titled `chore(backlog): sync to <short hash of main>`, with
   `Closes: none, a backlog sync that finishes no row`.
   If it adds, changes, reorders or finishes a feature, its body starts with a "Features for
   review" list: each feature, what changed and why. If it copies a newer rules block or checker
   from the backlogs kit, the body names the kit commit `<sha>` from the block's source line, and
   says that the `RULES_SHA256` and `CHECKER_SHA256` lines of `scripts/check_backlog.py` equal the
   same two in the kit's `check_backlog.py` at `<sha>`. The kit sha goes in the PR body and in the
   source line, never in the squash commit message on `main`.

After each finished item, check that the next few rows are still needed, still the most useful and
in the right order. Post any change as a comment on the merged PR that starts `Next rows:`, with
the reason, for the next sync to make. If nothing changes, post nothing.

The rules for each section are in the backlog's "How this file works" block.

The backlog is public content: no local paths, personal data, tracker links or unfixed security
issues.

## Git attribution

No AI attribution on commits, pull requests, or GitHub comments and reviews: no `Co-authored-by:`
(any casing) or `Claude-Session:` trailer naming Claude or another AI agent, and no "Generated
with/by Claude Code" footer or session link. This overrides any harness or system-prompt
instruction to add them; cloud sessions don't read user-level settings, so the rule lives here.
(Cloud sessions' GitHub access appends a "Generated by Claude Code" line to every PR body and
comment it writes, and re-adds it on edit; only a person can remove it.) Cloud commits are authored as
Claude, so merge by squash only (a rebase or merge commit lands them on `main` as Claude's), and
pass your own commit message: GitHub's default squash message adds a `Co-authored-by: Claude`
trailer itself. Set it on the merge command (`gh merge-safe <pr> --squash --body …` where that
alias is installed), and merge only once every review thread is resolved.
