# Compiling the 1978 program

Appendix D of the thesis prints the program listing, from `PROGRAM ELT9` to `ELMT9`: 35 routines.
[`thesis/12-appendix-d.md`](../thesis/12-appendix-d.md) keeps it as printed. This page says what a
modern compiler makes of that text. It is about compiling only: nobody here has run the program.

**Result.** GNU Fortran 13.3.0 accepts 25 of the 35 routines exactly as printed. It accepts all 35
after two kinds of change: 21 cards that use an old way to set several names at once, and six cards
with a slip. The thesis file is not changed; the changes live in
[`tools/compile_listing.py`](../tools/compile_listing.py).

`python tools/compile_listing.py` compiles both versions and fails if the result differs from the
one in [`tests/listing/compile.json`](../tests/listing/compile.json). It needs GNU Fortran, so it
runs on GitHub (`.github/workflows/compile-listing.yml`), on Ubuntu 24.04, for each pull request
that changes the listing, the tool or the recorded result.

Each printed line starts with the name and number of its punched card, such as `PANE  71`. Those
nine characters are dropped before compiling. So is the first card, `OVERLAY (SSAP,10,0)`: it
tells the loader where the program goes, and is not a FORTRAN statement.

## An old way to write it: 21 cards

`L1=L2=4` sets both names to 4. Standard FORTRAN never allowed it, but
[Control Data's FORTRAN Extended](http://bitsavers.computerhistory.org/pdf/cdc/cyber/lang/fortran/60305600G_Fortran_Extended_Version_4.1_197311.pdf)
did, and it has the listing's `OVERLAY` cards too. The thesis does not name its compiler, but this
one fits. The tool writes one assignment a line, the last name first, as that manual describes.

The cards: ALLO 11 to 18, 53, 62, 161 and 162; LVL2 10; LV22 7; LVL3 8; LVL4 7; SIN2 21, 22, 51
and 52; STOR 17.

## Slips: six cards

These are printed this way in the thesis; the scan was checked for each.

| Card | Printed | Compiled | Why |
|---|---|---|---|
| PANE 71 | `(IF(I),I=1,NNOD)` | `(IE(I),I=1,NNOD)` | The list read here is `IE`, declared on PANE 16. |
| PANE 81 | `IE1(I)=IF(I)` | `IE1(I)=IE(I)` | The same slip. A compiler accepts this card, taking `IF` for a function that does not exist. |
| PANE 317 | `5H   NSP,` | `6H   NSP,` | The text is six characters long, not five. The stray `P` spoils the FORMAT, so PANE 120 is refused too. |
| PANE 324 | `IGEN,//` | `IGEN,//)` | FORMAT 1015 never closes its bracket, so PANE 255 is refused too. |
| STEL 40 | no FORMAT 900 | `900 FORMAT(12I5)` added after it | STEL 22 writes with FORMAT 900, which this routine does not have. The one added is a guess, taken from FORMAT 900 of `LVL22` (LV22 94). It only changes how a printed list looks. |
| END4 14 | label `46` | label `48` | The loop on END4 12 ends at 48, and nothing uses 46. Without the end, END4 18, 26, 33 and 40 are refused. |

## Slips a compiler does not notice

These compile, so they are left as printed. Anyone who runs the program must decide on each.

- ALLO 151: `KT5=KTO+LT6`, where `KT6` fits.
- LVL3 69: `IC=0`, where the cards after it count with `IQ`.
- PANE 28 prints `NUMAT`, which nothing sets. The number read in is `NJMAT`.
- CALP 26 writes `NS`, which that routine never sets.
- LVLO 19 calls `ESTIF` with seven values; the `SUBROUTINE` line on ESTI 1 takes six.
- ELM9 101 and 109: a text count is one short.

## What is missing to run it

- `ESTIF`, `ELMA` and `ESTRES`, which make the matrices of the smallest elements, are printed as
  comments and a `RETURN`. Someone has to write them.
- Every other routine the program calls is in the listing, except `OVERLAY`, which belonged to the
  original computer. `ELMT9` calls it to load the program (part 8, which the first card
  writes as 10, in base eight).
- It was a part of a larger program, SAP4, which set up its memory, its files and its input.
  A small main program would have to do that instead.
