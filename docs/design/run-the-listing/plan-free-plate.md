# Plan: run the 1978 program on a second plate (SE-71)

The program in Appendix D gives the four frequencies of TABLE 4.1 for one plate, held along one edge
([result](../../fortran-listing.md)). This plan sets up a second plate, to see whether that match was
more than one lucky case. It merges before the first run, so the marks cannot be moved to fit the
answer.

## The question

Does the printed program also give the thesis's numbers for the free square plate of Fig. 4.1(b),
which nothing holds? TABLE 4.5 (p. 98) prints its first four frequencies, in the "Consistent Mass"
column: 3302, 4807, 6642 and 8585 cycles per second (cps).

This plate takes another path through the program. The first plate used level two elements that drop
the nodes on their sides (type 110), joined them at level three and mirrored the result at level four.
This one is a single level two element that keeps those nodes (type 102, Table 3.3 on p. 62), and the
program stops there.

## What runs

The listing, its changes, our element matrices and our main program are those of the
[first plan](plan.md). Three things are new.

**1. The input cards are ours.** Appendix C prints none for this plate. We write them by the
instructions on pp. 250 to 254:

| Card | Values | Where they come from |
|---|---|---|
| Control | 9, 1, 1, 1, 3 | As in the first run: one panel, one material, consistent mass, three freedoms a node |
| Material | 1, 30000, .3, .1, .000000733028 | Example 1's card. Section 4.2.2 says plate thickness and material are those of Section 4.2.1 |
| Nodes | 1, 16, then 1 to 16 | Fig. 4.1(b) shows 16 nodes on the edge |
| Card 1 | material 1, 5 nodes across, 1 element, no level four, 2.0 by 2.0, first width .5 | Fig. 4.1(b): a 2 in. square, 4 by 4 elements |
| Card 2 | 102 | The type printed in Fig. 4.1(b) |
| Card 3 | left out | One element, so nothing is coupled (p. 253) |
| Printing | 1, 0, 1 | As in example 1 |

**2. Our main program finds the matrices in another place.** Where the program leaves them depends on
the last level it ran. We add one card of our own after the thesis's cards, which tells our main
program which level that was. `PANEL` never reads it.

**3. The last step has no held nodes.** A free plate can also move as a rigid body, in three ways, each
at 0 cps. Section 4.2.2 deals with this by shifting the eigenvalues, and so do we: we solve
([K] + s[M]){φ} = λ[M]{φ}, and then ω² = λ - s. The shift s is (2π × 3302)², from the lowest printed
frequency, and it does not change the frequencies found. Rounding can leave a rigid body's ω² just
below zero, so the script counts by size: it must find exactly three values whose size is below that
of 1 cps, and none further below zero, or it stops. The next four are the result.

## The marks

| Mode | TABLE 4.5, cps | Passes within 0.1%, cps |
|---|---|---|
| 1 | 3302 | 3298.7 to 3305.3 |
| 2 | 4807 | 4802.2 to 4811.8 |
| 3 | 6642 | 6635.4 to 6648.6 |
| 4 | 8585 | 8576.5 to 8593.5 |

All four must pass. It is the mark of the first plan, and it can still say no. We tried a near miss: an
8 by 8 mesh with the same 16 nodes kept. Modes 2, 3 and 4 then miss, by 0.12%, 2.2% and 1.4%.

**We had seen an estimate before setting these marks.** The separate Python model of the first plan,
which uses none of the 1978 code, gives 3301.1, 4805.6, 6643.5 and 8589.3 cps for this plate. All four
are inside the marks. So, as before, the run tests the *printed program*, and not whether the table
can be reproduced.

## What is not tested

TABLE 4.5 also gives differences for a lumped mass. This run does not test that column.

## Rules for the run

The first plan's rules hold: a card of the listing is changed only if the program cannot run with it,
or the cards around it show it is wrong, and never because of the frequencies. The same three runs are
made: as printed, without the skip on `STAR` 17, and with other memory. The marks apply to the first.

One rule is new. **Our input cards are changed only if** they break an instruction on pp. 250 to 254.
Each such change is listed with its reason.

## What we publish

`docs/fortran-listing.md` gets the four frequencies beside the printed ones, whether or not they pass,
with a link to the run. It says that the input cards are ours and that the lumped column is not
tested. If a mode misses, the page says which and by how much, and the first result stays on the page.

## Decision

2026-12-25. Decision: a mode passes within 0.1% of TABLE 4.5. Data: an 8 by 8 mesh moves modes 2 to 4
by 0.12% or more; the table's rounding is at most 0.02%. Cost accepted: the marks were set after seeing
our own estimate, which is inside them. Revisit: only if the scan shows a printed frequency was
misread.
