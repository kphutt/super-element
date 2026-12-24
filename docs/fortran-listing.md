# Compiling and running the 1978 program

Appendix D of the thesis prints the program listing, from `PROGRAM ELT9` to `ELMT9`: 35 routines.
[`thesis/12-appendix-d.md`](../thesis/12-appendix-d.md) keeps it as printed. This page says what a
modern compiler makes of that text, and what the program gives when it is run on one plate.

**Result.** With the changes below and our own versions of the parts the listing leaves out, the
program gives the first four frequencies of TABLE 4.1, each within 0.1%.

## Compiling it

GNU Fortran 13.3.0 accepts 25 of the 35 routines exactly as printed. It accepts all 35
after two kinds of change: 21 cards that use an old way to set several names at once, and six cards
that each need one small change. The thesis file is not changed; the changes live in
[`tools/compile_listing.py`](../tools/compile_listing.py). The result comes from
[this run](https://github.com/kphutt/super-element/actions/runs/51674148999).

`python tools/compile_listing.py` compiles both versions and fails if the result differs from the
one in [`tests/listing/compile.json`](../tests/listing/compile.json). It needs GNU Fortran, so it
runs on GitHub (`.github/workflows/compile-listing.yml`), on Ubuntu 24.04, for each pull request
that changes the listing, the tool or the recorded result.

Each printed line starts with the name and number of its punched card, such as `PANE  71`. Those
nine characters are dropped before compiling. So is the first card, `OVERLAY (SSAP,10,0)`: it
tells the loader where the program goes, and is not a FORTRAN statement.

### An old way to write it: 21 cards

`L1=L2=4` sets both names to 4. Standard FORTRAN never allowed it, but
[Control Data's FORTRAN Extended](http://bitsavers.computerhistory.org/pdf/cdc/cyber/lang/fortran/60305600G_Fortran_Extended_Version_4.1_197311.pdf)
did, and it has the listing's `OVERLAY` cards too. The thesis does not name its compiler, but this
one fits. The tool writes one assignment a line, the last name first, as that manual describes.

The cards: ALLO 11 to 18, 53, 62, 161 and 162; LVL2 10; LV22 7; LVL3 8; LVL4 7; SIN2 21, 22, 51
and 52; STOR 17.

### One small change each: six cards

The scan shows each of these as our text has it. The program did run in the 1970s: Chapters IV and V
report its results. We cannot tell whether the cards that ran read the same as the printed ones.

| Card | Printed | Compiled | Why |
|---|---|---|---|
| PANE 71 | `(IF(I),I=1,NNOD)` | `(IE(I),I=1,NNOD)` | The list read here is `IE`, declared on PANE 16. |
| PANE 81 | `IE1(I)=IF(I)` | `IE1(I)=IE(I)` | The same letter. A compiler accepts this card, taking `IF` for a function that does not exist. |
| PANE 317 | `5H   NSP,` | `6H   NSP,` | The text is six characters long, not five. The stray `P` spoils the FORMAT, so PANE 120 is refused too. |
| PANE 324 | `IGEN,//` | `IGEN,//)` | FORMAT 1015 never closes its bracket, so PANE 255 is refused too. |
| STEL 40 | no FORMAT 900 | `900 FORMAT(12I5)` added after it | STEL 22 writes with FORMAT 900, which this routine does not have. The one added is a guess, taken from FORMAT 900 of `LVL22` (LV22 94). It only changes how a printed list looks. |
| END4 14 | label `46` | label `48` | The loop on END4 12 ends at 48, and nothing uses 46. Without the end, END4 18, 26, 33 and 40 are refused. |

## Running it on one plate

The program is run on the thesis's first input example (p. 258), the cantilever plate of TABLE 4.1.
A mode passes within 0.1% of the table. [The plan](design/run-the-listing/plan.md) set that mark
before the first run.

| Mode | TABLE 4.1, consistent mass, cps | This run, cps | Difference |
|---|---|---|---|
| 1 | 838 | 838.18 | 0.02% |
| 2 | 3614 | 3612.35 | 0.05% |
| 3 | 5350 | 5350.07 | 0.00% |
| 4 | 11930 | 11928.91 | 0.01% |

All four pass. The numbers come from
[the first run](https://github.com/kphutt/super-element/actions/runs/51678409471). GitHub marks that
run as failed because no result was recorded yet to compare it with.

This shows that the printed listing, with the changes on this page and our own element matrices,
gives these four numbers for this plate. It says nothing about the shear walls of Chapter V, or
about the matrices the original program used.

`python tools/run_listing.py` does the run and fails if the result differs from the one in
[`tests/listing/run.json`](../tests/listing/run.json). It runs on GitHub, after the compile check.

### What is ours

- **The smallest element's stiffness and mass**, `ESTIF` and `ELMA`. The listing prints them as
  comments and a `RETURN`. Ours follow reference [6], which p. 76 names, and are tested alone before
  each run: against that book's printed coefficients, for symmetry, for no force when the plate moves
  as a rigid body, and for total mass. The copy of the book we read shows Table 5.1 and the mass
  matrix (11.72) in full, but Tables 5.2 and 5.3 only in part. We worked out the rest of those two
  from the same deflection function. `ESTRES`, for stresses, stays empty: this example asks for none.
- **A small main program**, in place of SAP4, the larger program this was a part of. It sets up the
  memory and files, calls `PANEL`, and copies out the two matrices. `ELT9` and `ELMT9`, the routines
  that talk to SAP4, are left out.
- **The last step.** `tools/run_listing.py` holds nodes 1 to 5 fixed and solves for the frequencies.
- **The number size.** Every number takes 64 bits.

The Fortran is in [`tools/run_listing.f`](../tools/run_listing.f). One input card is changed: `IMAS`
is 1, the consistent mass, where the card prints 2.

### Three more cards changed

| Card | Printed | Run | Why |
|---|---|---|---|
| LVL3 69 | `IC=0` | `IQ=0` | The loop after it counts with `IQ`, which must start again at zero, as it does on LVL3 35. Nothing in the routine uses `IC`. |
| PANE 243, PANE 249 | `CALL STORE12(NTAP,N,200,...)` | the same, with a variable set to 200 | `STORE12` writes to this argument, and a modern program may not write to a constant. |

ALLO 151, `KT5=KTO+LT6`, looks like a slip for `KT6`, but it is run as printed.

### What the result does not depend on

The program is run twice more, and both runs give the same four numbers to 0.01 cps:

- **Without the skip on STAR 17.** That card skips a row whose stiffness term is exactly zero, even
  when its mass term is not, which drops a term of Eq. (3.10) on p. 41.
- **With other memory.** Some old computers started memory at zero. Here the routines' own variables
  start with junk instead, apart from those that share memory with others.

Some old compilers ran every loop at least once. No loop in this example is ever empty, so that makes
no difference.
