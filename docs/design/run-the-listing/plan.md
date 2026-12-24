# Plan: run the 1978 program on one plate (SE-70)

Nobody here has run the program in Appendix D. This plan says what we will run, what is ours, and
what counts as a match. It merges before the first run, so the marks cannot be moved to fit the
answer.

## The question

Does the printed program still give the thesis's numbers? The test is input example 1 on printed
p. 258, the cantilever plate of Fig. 4.1(a). TABLE 4.1 prints its first four frequencies, in the
"Consistent Mass" column: 838, 3614, 5350 and 11930 cycles per second (cps).

## What runs

1. **The listing**, taken from `thesis/12-appendix-d.md` by `tools/compile_listing.py`, with the
   changes `docs/fortran-listing.md` already lists.
2. **The input cards** of example 1, with one change. The card prints `IMAS` 2, the lumped mass; we
   set it to 1, the consistent mass (p. 250), because that is the column we compare with.
3. **Our own `ESTIF` and `ELMA`**, the smallest element's stiffness and mass. The listing leaves
   them out (p. 263). Page 76 says the element is a non-conforming plate bending element from
   reference [6], Przemieniecki's *Theory of Matrix Structural Analysis* (1968). We use its
   section 5.12 (from p. 115; deflection function (5.263), Tables 5.1 to 5.3) and its section 11.11
   (from p. 305; mass matrix (11.72)). The third routine, `ESTRES`, is for stresses, which this
   example does not ask for.
4. **Our own main program**, standing in for SAP4. It sets up the memory and files, calls the panel
   routine and copies the stiffness and mass matrices it makes from memory, in full. (The ones the
   program prints have four digits, too few for the marks below.) A short script then holds nodes 1
   to 5 fixed, as the cards say, and solves for the frequencies. All numbers are 64-bit.

All of it runs on GitHub, through one committed command.

## The marks

| Mode | TABLE 4.1, cps | Passes within 0.1%, cps |
|---|---|---|
| 1 | 838 | 837.2 to 838.8 |
| 2 | 3614 | 3610.4 to 3617.6 |
| 3 | 5350 | 5344.7 to 5355.3 |
| 4 | 11930 | 11918.1 to 11941.9 |

All four must pass. The reason for 0.1%:

- It is wide enough for the table's rounding, which is at most 0.06% (0.5 in 838).
- It is tight enough to notice a wrong set-up. We tried a near miss: keep all 24 nodes on the
  plate's edge instead of the example's 16. Modes 2, 3 and 4 then miss, by 0.14%, 0.9%
  and 0.9%.

**We had seen an estimate before setting these marks.** A separate model of the same plate, written
in Python with the same kind of element and none of the 1978 code, gave 838.2, 3612.4, 5350.1 and
11928.9 cps. All four are inside the marks. So the run does not test whether the table can be
reproduced. It tests whether the *printed program*, with its own way of joining and shrinking the
elements, reproduces it.

## Rules for the run

- **Our two matrices are tested first, alone:** symmetric, no force when the plate moves as a rigid
  body, the right total mass, and equal to the coefficients printed in reference [6].
- **A card is changed only if** the program cannot run with it, or the cards around it show it is
  wrong. Never because of the frequencies. Each change is listed with its card and its reason.
- **Three cards we already expect to look at.** `LVL3` 69 sets `IC` to zero where the loop after it
  counts with `IQ`. `ALLO` 151 sets `KT5` a second time where `KT6` fits. `PANE` 243 and 249 pass the
  number 200 to `STORE12`, which then writes to it.
- **One card stays as printed, and is also run changed.** `STAR` 17 skips a row whose stiffness term
  is exactly zero, even when its mass term is not. That drops a term of Eq. (3.10) on p. 41, and
  rounding in our own `ESTIF` can decide when it happens. The marks apply to the run with the card
  as printed. A second run without the skip is published beside it, whatever it gives.
- **Old habits of the first computer** may need help too: memory that starts at zero, and loops that
  always run once. If a run depends on either, the page says so.

## What we publish

`docs/fortran-listing.md` gets the four frequencies beside the printed ones, whether or not they
pass, with a link to the run. It says which matrices and which program parts are ours. If a mode
misses, the page says which and by how much. We look for the cause under the rules above, and the
first result stays on the page.

A pass means this: the printed listing, with the listed changes and our own element matrices, gives
these four numbers for this plate. It says nothing about the shear walls of Chapter V or about the
matrices the original program used.

## Decision

2026-12-24. Decision: a mode passes within 0.1% of TABLE 4.1. Data: the table's rounding is at most
0.06%; keeping 24 edge nodes instead of 16 moves modes 2 to 4 by 0.14% or more. Cost accepted: the
marks were set after seeing our own estimate, which is inside them. Revisit: only if the scan shows
a printed frequency was misread.
