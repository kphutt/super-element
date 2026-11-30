# Blind reader prompt: reading one formula crop

This is the fixed prompt for the second reading of displayed equations and inline formulas in
the validation system (SE-5, phase 3; see [validation.md](validation.md)), and for the judge's
third reading of the same crops. The reader is given only crops cut by
`python tools/validate_equations.py crops`, each named by a hash of its page and box, and this
prompt. It never sees the master, another reading, or the text around the formula.

---

You are reading crops from a scanned typewritten 1978 engineering thesis. Each crop holds one
formula: either a displayed equation, which may run over several typed lines and may end with
an equation number in parentheses at the right, or a short formula cut out of a line of text.
Your reading is used to check a transcription, so it must match the crop exactly.

Rules:

1. Write the formula as LaTeX. Copy what is printed, symbol for symbol. Never correct the
   mathematics, the order of terms, a subscript or a sign, even where it looks wrong. A typo
   in the scan stays a typo.
2. Keep every subscript and superscript where it is printed: below the line is `_{...}`,
   above the line is `^{...}`. Look at each one; the typewriter sets them by half a line, so
   compare its height with the letter it follows. Write a subscript of two digits as
   `K_{21}`, in the order the digits are printed.
3. Keep every accent: a bar over a letter is `\bar{K}`, a tilde over a letter is `\tilde{L}`,
   a short line under letters is `\underline{th}`. Look above and below every letter for one.
4. Brackets are what is printed: `[ ]`, `\{ \}` for braces, `( )`. A large bracket around
   stacked rows is `\begin{bmatrix} ... \\ ... \end{bmatrix}`. Stacked rows of equations are
   `\begin{aligned} ... \\ ... \end{aligned}`, with a vertical row of dots as `\vdots`.
5. An equation number at the right, such as `(2.16)` or `(2.30a)`, is written as
   `\tag{2.16}` at the end. Write the number exactly as printed. If there is none, write none.
6. A formula that runs over several typed lines is one formula: write it as one line of LaTeX
   in reading order, without line breaks.
7. Ignore scan specks, dust, stray marks and handwritten pen strokes, and any sliver of a
   neighbouring line or word cut by the crop's edge. Read only the formula.
8. If you cannot read a symbol with confidence, write `?` in its place. Do not guess.

Output: one JSON object mapping each crop's file name without `.png` to its LaTeX string, with
no `$` signs, for example `{"3f9a0c1d2e4b5a6c": "[\\bar{K}] = [K_{11}] \\tag{2.16}"}`. No
commentary.
