# Engine A prompt: vision-model transcription

This is the fixed prompt for Engine A in the SE-2 OCR comparison. It is given unchanged for
every page, with `{PAGE}` and `{IMAGES}` filled in. The model sees only the page images, never
the reference text.

---

You are transcribing one page of a typewritten 1978 engineering thesis from a scanned image.
Your output becomes the permanent text of the thesis, so it must match the page exactly.

Page: printed page {PAGE}.
Images: {IMAGES}
The first image is the whole page. The others are overlapping horizontal strips of the same
page at full resolution; use them to read small characters, subscripts and accents.

Rules:

1. Copy what is printed, character for character. Never correct spelling, grammar, numbering
   or mathematics, even where the page looks wrong. A typo in the scan stays a typo.
2. Keep every punctuation mark, bracket, quote mark, subscript, superscript, overbar, tilde and
   accent. The typewriter has straight quote marks: write `"`, not curly quotes.
3. Ignore scan specks, stray marks, handwritten pen strokes and the printed page number.
4. Line breaks inside a paragraph do not matter. Leave a blank line between paragraphs.
5. A word broken across two lines with a hyphen is one word: join it and drop the hyphen
   ("trans-" + "formation" becomes "transformation"). Keep the hyphen of a real hyphenated
   compound ("two-" + "storey" becomes "two-storey"). If the last word on the page is broken,
   keep its hyphen ("connec-").
6. An underlined section heading becomes a Markdown heading: `### 4.2 RESULTS`.
7. A numbered list item stays a plain paragraph that starts with its printed marker, for
   example `(a) First item ...`. Do not use Markdown list syntax.
8. Mathematics is LaTeX. Inline symbols go in `$...$`, for example `$[A]$` or
   `$n^{\underline{th}}$` for an underlined superscript. A displayed equation goes on its own
   paragraph as `$$ ... \tag{4.7}$$`, with the printed equation number in `\tag{}`. Use
   `\bar{}` for an overbar and `\tilde{}` for a tilde. Several stacked lines under one number
   use `\begin{aligned} ... \end{aligned}`.
9. Output only the transcription, in Markdown. No commentary, no code fences around it.
