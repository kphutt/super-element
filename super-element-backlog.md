<!-- backlog-format: 4 -->
# super-element backlog

Open work for super-element. Closed work is in [super-element-archive.md](super-element-archive.md). Facts git can't show are in [super-element-notes.md](super-element-notes.md). The rules for this file are at the [bottom](#how-this-file-works).

## Links

- Repo: https://github.com/kphutt/super-element
- Board: this file
- Design: [ADR 0001](docs/decisions/0001-markdown-first-digitization.md) and the [digitization brainstorm](docs/design/thesis-digitization/brainstorm.md)
- Ask for work: [open an issue](https://github.com/kphutt/super-element/issues/new/choose)

## Overview

**Goal:** the whole 1978 thesis exists as Markdown whose text, equations, tables and diagrams match the scan, with a check that proves it.

**Background:** a printed page number and a PDF index differ by an offset that rises at each unnumbered chapter divider (see `docs/page-map.md`). The scan has no text layer, so every word comes from reading page images. A model is a structured finite-element diagram kept as JSON, and `verified: false` means it has not yet passed the check.

Next ID: SE-72

## Needs the maintainer

- SE-51: run `pip install --require-hashes -r tools/requirements.txt` and `python tools/fetch_scan.py`, then `python tools/review_sheet.py --all --sample 30 --seed 1`, open the page it writes and mark each of the 30 right, wrong or unsure, and click "Save answers"
- SE-67: open [the rows as they stood](https://github.com/kphutt/super-element/blob/d681370d7339fa042f5d8ac492e6c89bd7b790f3/super-element-backlog.md) and check each reading named under SE-52, SE-53, SE-56, SE-59 and SE-67 against the scan, in as many sittings as you like, one chapter at a time
- SE-20: finish the text with the author, and say when it may be published
- SE-15: say whether to ask Concordia University's library for a scan of printed p. 232 from its own copy (call number TA 648.4 H8+ 1978), and who sends the request
- SE-22: say whether to publish a new release of the explainer page now that the whole thesis is converted

## Features

| Feature | Outcome | Done when | Rows |
|---|---|---|---|
| Faithful digitization | A reader gets the whole thesis as Markdown whose text, equations, tables and diagrams match the scan | `python tools/validate.py --complete` exits 0 with the scan in place, and `thesis/` holds every chapter file listed in `ROADMAP.md`, `00-front-matter.md` included | SE-15, SE-51, SE-67, SE-68 |
| About the author | A reader learns who wrote the thesis and what else the author published | `docs/author-publications.md` and the README "About the author" section exist, the author has reviewed them, and every link in them opens the page it names | SE-20 |
| Explainer stays current | A visitor to the explainer page sees the latest milestone | The two commands in the notes file's "How to check the explainer page" bullet pass against https://explainers.kphutt.com/super-element/: the first prints `found` for the status phrase recorded there, and the second prints nothing | SE-22 |

## In progress

| # | Item | Who | Description | Next step | Done when |
|---|---|---|---|---|---|
| | Nothing in progress | | | | |

## Blocked

| # | Item | Who | Description | Next step | Done when | Since |
|---|---|---|---|---|---|---|
| | Nothing blocked | | | Waiting on: ... | | YYYY-MM-DD |

## Ready to build

| # | Item | Who | Description | Next step | Done when |
|---|---|---|---|---|---|
| SE-51 | Read a sample of the agent-settled entries | maintainer | An agent, not a person, settled 1,305 differences between two readings of the scan: 591 in the text, equations and tables, and 714 in the printer output of Appendices C and D. A sample of 30 of the 591 (it leaves the printer output out) shows how often the agent was wrong, which decides whether anyone needs to read the rest. | Ask: run `pip install --require-hashes -r tools/requirements.txt` and `python tools/fetch_scan.py`, then `python tools/review_sheet.py --all --sample 30 --seed 1`, open the page it writes and mark each of the 30 right, wrong or unsure, and click "Save answers". An agent then runs `python tools/review_sheet.py --score` on the saved answers and corrects any wrong reading | `python tools/validate.py` prints `clean`, and the notes file's Decisions section has a line that contains `SE-51 sample:`, the counts of wrong and unsure readings and the decision to stop there or read more, which a new row then tracks; today `git grep "SE-51 sample:" -- super-element-notes.md` prints nothing |
| SE-67 | Check the doubtful readings against the scan | maintainer | An agent read each worn, blotted or over-typed spot on the scan and listed the ones it was least sure of, from the front matter to Appendix D. A person must look at each before its chapter is called verified. | Ask: open [the rows as they stood](https://github.com/kphutt/super-element/blob/d681370d7339fa042f5d8ac492e6c89bd7b790f3/super-element-backlog.md) and check each reading named under SE-52, SE-53, SE-56, SE-59 and SE-67 against the scan, in as many sittings as you like, one chapter at a time. SE-67's row there names five places and points to the lists in #76, #82, #83, #84, #86 and #89. Correct a wrong reading in the chapter file and in its ledger entry where it has one | A person has confirmed or corrected every reading Next step names, and `python tools/validate.py` prints `clean` |

## Needs definition

| # | Item | Who | Description | Next step | Done when |
|---|---|---|---|---|---|
| SE-20 | Write the author's full biography and publications | maintainer | The author's full biography and publications list, in `docs/author-publications.md` and the README "About the author" section, from published sources and with the author's review. They give readers context for the thesis. | Ask: finish the text with the author, and say when it may be published | Open: `docs/author-publications.md` and the README "About the author" section exist, each paper keeps its authors in published order and says who led it, the author has reviewed them, and a person has opened each link that could not be checked automatically |
| SE-15 | Recover printed p. 232 from another copy | maintainer | Printed p. 232 and references [65] to [73] are missing from the scan, and the university's PDF is the same file. The library's own copy may hold the page; the microfiche at Library and Archives Canada (thesis NK43218) is the second place to ask, because it may have been filmed from the same pages. | Ask: say whether to ask Concordia University's library for a scan of printed p. 232 from its own copy (call number TA 648.4 H8+ 1978), and who sends the request | Open: p. 232 is stored with a page-map update, or the notes file says no copy holds it |
| SE-68 | Pick the few numbers that steer the digitization | agent | One to three numbers should say how far the text can be trusted and which pages need another look. Each must change a decision, or it is dropped. | Needs definition: waits under the Deferred line of 2026-12-26 in the notes file, until the SE-51 sample is scored. Starting idea: plant known mistakes on a page and count how many each reader catches. Then, for each number: its question, its source, its value, its pass mark and the decision it changes | Open: one committed command prints each number, a known-bad case makes it fail, and the notes file records the values and one decision made with them |
| SE-22 | Update the explainer page as milestones land | maintainer | The explainer page should track the project, one release at a time, each with the maintainer's approval to publish. | Ask: say whether to publish a new release of the explainer page now that the whole thesis is converted. After a release, the next sync updates the status phrase and runs both commands in the notes file's "How to check the explainer page" bullet | Open: the page shows the latest milestone and a link check finds no broken link |

## How this file works

<!-- backlog-rules v2. -->

Rules block from kphutt/skills backlogs at 1414b3b535c2bada855b5f51bcc4fa077ad62e85.

- One writer. Only the maintainer's backlog-sync PRs (titled `chore(backlog):`) edit this file, the archive and the notes. The backlog step runs from `main` after merges, as its own small PR, one at a time. Feature PRs, contributor PRs included, never edit these three files.
- Closing. A PR names the item it finishes with a `Closes: SE-12` line in its body, or `Closes: none, <reason>`. After merge, the backlog step moves the row to the archive with the PR, the commit and, once a release contains it, the version. If a PR closes a row and also edits the board, its archive row cites "the commit that adds this row", and the next sync replaces that with the full hash. If the PR that opened a row never merged, the archive row cites the PR that replaced it, and that sync PR says `Closes: none, <reason>`.
- IDs. Every item has a permanent ID that is never reused. The `SE-` prefix keeps GitHub from reading it as an issue or PR number. Only the backlog step assigns IDs, from the `Next ID` line near the top of this file, and raises it in the same commit.
- Order. A row's position is its order. The next item is the top row of In progress, or else the top row of Ready to build. A Features table ranks Ready to build (see Features). The top In progress row names its PR in Description or Next step, and its Next step says when with `Waiting on:`, once, when, if, until or after; the top Ready to build row names a PR, path or link to start from.
- Sections are status. In progress: one of our own open PRs, draft allowed, carries the item's `Closes:` line. Blocked: waiting on something named in Next step, since the date in Since. A row that reads "blocked, then only if X" is a decision, not a wait: it goes in Needs definition with Who set to the person who decides. Ready to build: defined, with a Done when. Needs definition: not yet ready to build. On hold: parked by the maintainer (see On hold).
- Decision rows. A design question is a Needs definition row with Who `maintainer`. Its Next step starts `Missing: ` and names the choice still to make. Its Done when is "a merged change to <doc> § <section>", naming the doc and the section that will hold the answer.
- Features. An optional `## Features` section holds one table that says which open rows serve which feature: a short name, the outcome in one sentence that says who notices it, a runnable Done when, and the row IDs in the Rows cell, the only place that link is written. Every open row, Needs definition, On hold and Research included, is listed under exactly one feature. A Rows cell lists only open rows, never archived ones. The maintainer sets their order; agents manage the features and rows.
- Features for review. A sync PR that adds, changes, reorders or finishes a feature, or moves a row out of On hold, starts its body with a short list of each, saying what changed and why. An agent marks a feature done once its Done when is met and every one of its rows is closed or moved, and links the proof in that list, so the PR does not wait for an answer. The maintainer reopens a feature by saying so. A PR that changes only rows needs no list.
- Feature order. The top feature comes first, and Ready to build rows follow it, except where a Blocks or Blocked by link says otherwise.
- Finishing a feature. Once a PR or a check shows its Done when held, the same PR adds one line under `## Features done` in the notes file (the date, the feature name, the IDs of the rows it shipped (from the archive), and the PR or check that showed the Done when held) and removes the feature's row from the table.
- Needs the maintainer. An optional `## Needs the maintainer` section, after `Next ID` and above In progress, lists in one place every open row whose Who is `maintainer`. Each line is `- <ID>: <the one thing the maintainer must do>`, a copy of the first sentence of the row's ask (see Who), or the one line `- none`. It is an index, not a status: nothing moves, and the row's Who and its own section stay the source of truth. Every listed row exists, is open and has Who `maintainer`, and every open row with Who `maintainer` is listed. Who is `maintainer` here only when the maintainer must act now: a reserved action (a publish, an install, new access, a secret value, a public post), or a decision that blocks ready work and that data cannot settle. A row the maintainer parked in On hold also has Who `maintainer`, since only they can move it out, and its index line says what they must decide (for example "say go or keep holding"). A row parked under a recorded Deferred line with a reopen trigger has Who `agent`, even in On hold, and the agent re-checks the trigger. When the trigger fires, the agent sets Who to `maintainer`, says in the Next step that the trigger fired, and lists the row in the index, so the maintainer decides whether to move it out. A choice that no data ranks becomes a Dial or Deferred line with Who `agent`, never an ask, unless deferring it would block ready work (then it is a decision row with Who `maintainer`), and a wording approval is settled by review, so Who is `agent`.
- On hold. An optional `## On hold` section, after Needs definition, parks work until the maintainer says go. It is not Blocked: nobody else is being waited on. Columns are the Blocked ones, Who is `maintainer` unless the row is parked under a recorded Deferred line with a reopen trigger, which sets Who to `agent` and names the line as `Deferred line of <date>` in its Next step, and Since is the date it was parked. Next step starts `Ready: ` and the first concrete step (Done when is then a runnable check. `Open:` marks a Done when that is still a question, so a `Ready:` row never starts it) or `Needs definition: ` and what is missing. Agents never pick an On hold row. Only the maintainer moves one out, in a `chore(backlog):` PR listed under Features for review, or stated in the PR body for a row in no feature, in a backlog with no Features table. A row in In progress or Ready to build never says `Blocked by` an On hold row. A feature whose open rows are all On hold stays in the Features table, last.
- Decide before measuring (optional). When work runs experiments, a migration or a measured comparison, its plan merges as its own PR before the first run. The check: the plan PR's merge time comes before the first run's start time. Delete this line if the project runs no such work.
- Work with no PR, such as a settings change, stays in Ready to build until the backlog step archives it. A settings row closes only after the setting is read back.
- Who. Whoever must act now. `agent`: any agent may pick it up. `maintainer`: the maintainer must act now, for a reserved action (such as a secret value or an account setting) or a decision that blocks ready work and that data cannot settle. A row set to `maintainer` only for a policy decision goes back to `agent` once that decision is written down, for example in AGENTS.md. A row with Who `maintainer` is its gate's one home: outside On hold, its Next step starts `Ask: ` and the one thing the maintainer must decide or do (a decision, an approval, a login, or a reserved action such as a publish, new access or a secret value), and a decision row's `Missing: ` counts as its ask. Any other row that waits on the maintainer names that row's ID and does not restate the ask.
- Row bar. A Description is at most two sentences: what the item is and why it matters. Detail goes in the linked issue or decision record, or in the notes file when the row has neither. A Description may not promise more than its Done when checks. Split the rest into rows of their own, and name them. A Next step names the condition to check, not a snapshot of today: "update the branch if it conflicts with main", not "it is behind main".
- Public. This file is public. It never holds an unfixed security issue, a private link, personal data or a local path. People appear only by @handle.
- Seeding. A backlog PR from `main` may add or re-plan many rows at once. It follows every other rule here.
- Asking for work. Open a GitHub issue. Accepted issues become rows that cite the issue number. The board holds planned work: ours, plus accepted issues.
- Outside pull requests. An outside PR never edits a row while it is open. At merge, the maintainer's squash message adds `Closes: SE-12`, and the next backlog step archives the row with the PR and credits the @handle. Before starting a row, check for an open PR that links its issue, and review that PR instead. Open PRs are reviewed before the board's next item.
