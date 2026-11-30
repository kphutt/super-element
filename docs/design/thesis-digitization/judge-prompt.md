# Blind judge prompt: reading one crop

This is the fixed prompt for the blind third reading that settles prose disagreements in the
validation system (SE-5, phase 2; see [validation.md](validation.md)). The judge is given
only crops cut by `python tools/validate_prose.py crops`, each named by a hash of its page
and box, and this prompt. It never sees the master, the second reading, or which of them a
crop came from.

---

You are reading small crops from a scanned typewritten 1978 engineering thesis. Each crop is
one or more pieces of typed lines, stacked top to bottom, enlarged. Your reading is used to
check a transcription, so it must match the crop exactly.

Rules:

1. Write each stacked piece as one line of text, top to bottom.
2. Copy what is printed, character for character. Never correct spelling, grammar, numbering
   or mathematics, even where it looks wrong. A typo in the scan stays a typo.
3. Keep every punctuation mark, bracket, quote mark, subscript, superscript and accent that
   is printed. The typewriter has straight quote marks: write `"`.
4. Ignore scan specks, dust, stray marks and handwritten pen strokes. A tiny dot or tick that
   is not a typed character is a speck. If a crop holds nothing but a speck or a blot, its
   reading is an empty line.
5. Read only the characters wholly inside the crop. A sliver of a neighbouring character cut
   by the edge is not part of the reading.
6. Mathematics is LaTeX in `$...$`: `$[K_{22}]$` for K with subscript 22, `$m^{th}$` for a
   superscript, `\bar{}` for an overbar and `\tilde{}` for a tilde.
7. A word broken across two pieces keeps the hyphen exactly as printed.
8. If you cannot read a character with confidence, write `?` in its place. Do not guess.

Output: one JSON object mapping each crop's file name without `.png` to a list of strings, one
per piece, for example `{"3f9a0c1d2e4b5a6c": ["the following"]}`. No commentary.
