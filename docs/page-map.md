# Page map

Maps each printed page number of the thesis to its index in `source/Peter-Thesis.pdf` (run `python tools/fetch_scan.py` first to download it; 313
pages, indices 0 to 312, counted from 0). The full map, one entry per index, is
[`source/page-map.json`](../source/page-map.json). It is built by `tools/build_page_map.py` from
numbers read by eye off rendered pages; `tools/montage_pagenums.py` makes the contact sheets
used for the reading. Every printed number sits at the top right of its page, upright, even on
the sideways FORTRAN pages.

Each chapter, reference list and appendix opens with an unnumbered divider page (the title on
an otherwise empty sheet). The divider's index is the section's start index below. Every other
page carries a printed number. There are no unnumbered figure or table pages and no blank pages.

| Section | Start index (divider) | First numbered index | Last index | Printed pages | Offset (index minus printed) |
|---|---|---|---|---|---|
| Front matter | 0 (title page) | 1 | 19 | i to xv | n/a |
| Chapter I | 20 | 21 | 30 | 1 to 10 | 20 |
| Chapter II | 31 | 32 | 54 | 11 to 33 | 21 |
| Chapter III | 55 | 56 | 95 | 34 to 73 | 22 |
| Chapter IV | 96 | 97 | 138 | 74 to 115 | 23 |
| Chapter V | 139 | 140 | 244 | 116 to 220 | 24 |
| Chapter VI | 245 | 246 | 249 | 221 to 224 | 25 |
| References | 250 | 251 | 258 | 225 to 231, 233 | 26 (225 to 231), 25 (233) |
| Notation | 259 | 260 | 264 | 234 to 238 | 26 |
| Appendix A | 265 | 266 | 269 | 239 to 242 | 27 |
| Appendix B | 270 | 271 | 272 | 243 to 244 | 28 |
| Appendix C | 273 | 274 | 291 | 245 to 262 | 29 |
| Appendix D | 292 | 293 | 312 | 263 to 282 | 30 |

Within a section the offset is constant. It rises by one at each divider page, and drops by
one across the missing printed page 232 (below).

## Front matter

| Index | Printed | Content |
|---|---|---|
| 0 | none | Title page |
| 1, 2 | i, ii | Abstract |
| 3 | none | Divider: Acknowledgements |
| 4 | iii | Acknowledgements |
| 5 | none | Divider: Table of Contents |
| 6 to 9 | iv to vii | Table of contents |
| 10 | none | Divider: List of Tables |
| 11, 12 | viii, ix | List of tables |
| 13 | none | Divider: List of Figures |
| 14 to 19 | x to xv | List of figures |

## Rotated pages

Appendix D indices 295 to 312 (printed 265 to 282) are the FORTRAN listing, scanned sideways;
each was checked at full size. Indices 293 and 294 (printed 263 and 264) are upright text.

## Printer output

Appendix C indices 287, 288, 290 and 291 (printed 258, 259, 261 and 262) hold printer output, scanned
upright. The map marks each one `"printout": true`.

## Cross-check against the table of contents

The table of contents (printed iv to vii) cites these starts. All match the map:

| Entry | TOC page | Index | Matches |
|---|---|---|---|
| Abstract | i | 1 | yes |
| Acknowledgements | iii | 4 | yes |
| List of Tables | viii | 11 | yes |
| List of Figures | x | 14 | yes |
| Chapter I | 1 | 21 | yes |
| Chapter II | 11 | 32 | yes |
| Chapter III | 34 | 56 | yes |
| Chapter IV | 74 | 97 | yes |
| Chapter V | 116 | 140 | yes |
| Chapter VI | 221 | 246 | yes |
| References | 225 | 251 | yes |
| Notation | 234 | 260 | yes |
| Appendix A | 239 | 266 | yes |
| Appendix B | 243 | 271 | yes |
| Appendix C | 245 | 274 | yes |
| Appendix D | 263 | 293 | yes |

The table above covers chapter, appendix and front-matter starts. Section-level entries are
checked in the next section.

## Section-level check against the table of contents

**Method.** The table of contents (printed iv to vii, indices 6 to 9) was read from renders and
every section-level entry was transcribed: number, title and printed page. That gives 70
entries, 5 in Chapter I, 9 in II, 16 in III, 11 in IV and 29 in V; Chapter VI, the references,
the notation and the appendices have no section entries. For each entry,
`source/page-map.json` gave the PDF index of its printed page. That page was rendered at 100 DPI
and the section heading was read off it by eye. The 70 entries fall on 63 distinct pages.
`tools/check_toc.py` holds the transcribed entries, does the lookup and renders the pages;
run `python tools/check_toc.py OUT_DIR` to repeat it. The headings were confirmed by a person
reading the renders; the scan has no text layer, so nothing is matched by machine.

**Result.** All 70 headings are on the page the table of contents cites, and that page is the
index the map gives. No heading sits on a neighbouring page, and no printed number or divider in
the map needed a change. `source/page-map.json` is unchanged. Three wording differences between the
table of contents and the thesis pages remain. None moves a page, and the thesis is left as
printed.

| Entry | Title | TOC page | Index | Heading on that page | Note |
|---|---|---|---|---|---|
| 1.1 | General | 1 | 21 | yes |  |
| 1.2 | Review of Previous Work | 3 | 23 | yes |  |
| 1.2.1 | Static substructuring | 3 | 23 | yes |  |
| 1.2.2 | Dynamic substructuring | 5 | 25 | yes |  |
| 1.3 | Present Study | 8 | 28 | yes |  |
| 2.1 | Introduction | 11 | 32 | yes |  |
| 2.2 | Reduced Equilibrium Equations in Dynamic Analysis | 11 | 32 | yes |  |
| 2.3 | Review of Rayleigh-Ritz Analysis | 15 | 36 | yes |  |
| 2.4 | Static Condensation | 18 | 39 | yes |  |
| 2.5 | Component Mode Synthesis | 22 | 43 | yes |  |
| 2.6 | Super-Finite Element Technique | 27 | 48 | yes |  |
| 2.6.1 | Reduction of Static Equilibrium Equations | 28 | 49 | yes |  |
| 2.6.2 | Reduction of Dynamic Equilibrium Equations | 29 | 50 | yes |  |
| 2.7 | Concluding Remarks | 31 | 52 | yes |  |
| 3.1 | Introduction | 34 | 56 | yes |  |
| 3.2 | Numerical Considerations for the Reduction Procedure | 36 | 58 | yes |  |
| 3.2.1 | Block elimination | 38 | 60 | yes |  |
| 3.2.2 | Step elimination | 40 | 62 | yes |  |
| 3.2.3 | Comparison of the two procedures | 42 | 64 | yes |  |
| 3.3 | The Multilevel Growth Scheme | 45 | 67 | yes |  |
| 3.3.1 | General scheme | 45 | 67 | yes |  |
| 3.3.2 | Description of the suggested scheme | 46 | 68 | yes |  |
| 3.3.2.1 | Level zero | 47 | 69 | yes |  |
| 3.3.2.2 | Level one | 48 | 70 | yes |  |
| 3.3.2.3 | Level two | 49 | 71 | yes |  |
| 3.3.2.4 | Level three | 50 | 72 | yes |  |
| 3.3.2.5 | Level four | 52 | 74 | yes |  |
| 3.4 | Stress Recovery | 53 | 75 | yes |  |
| 3.5 | Storage Scheme | 57 | 79 | yes |  |
| 3.6 | Discussion and Concluding Remarks | 58 | 80 | yes |  |
| 4.1 | Introduction | 74 | 97 | yes |  |
| 4.2 | Plate Bending Vibrations | 76 | 99 | yes |  |
| 4.2.1 | Single panel element as cantilever plate | 77 | 100 | yes |  |
| 4.2.2 | Single panel element as free-free plate | 81 | 104 | yes |  |
| 4.2.3 | Assembly of panel elements as cantilever plate | 82 | 105 | yes |  |
| 4.3 | Structural Problems in Membrane Action | 83 | 106 | yes |  |
| 4.3.1 | Single bay shear wall with varied floor mass intensity | 84 | 107 | yes |  |
| 4.3.2 | Free vibration of a coupled shear wall | 87 | 110 | yes |  |
| 4.3.3 | Static analysis of a coupled shear wall | 89 | 112 | yes |  |
| 4.3.4 | Stress recovery for cantilever beam | 90 | 113 | yes |  |
| 4.4 | Summary | 91 | 114 | yes |  |
| 5.1 | Introduction | 116 | 140 | yes |  |
| 5.2 | Components of Panel Structures | 120 | 144 | yes |  |
| 5.2.1 | Overall structural functioning | 120 | 144 | yes |  |
| 5.2.2 | Panels | 122 | 146 | yes |  |
| 5.2.3 | Joints | 122 | 146 | yes |  |
| 5.3 | Description of Structure and Analytic Considerations | 124 | 148 | yes |  |
| 5.3.1 | Geometric and material properties | 124 | 148 | yes |  |
| 5.3.2 | Connector model and connector stiffnesses | 125 | 149 | yes |  |
| 5.3.3 | Summary of assumptions | 127 | 151 | yes |  |
| 5.3.4 | Response spectrum analysis | 129 | 153 | yes |  |
| 5.4 | Parametric Investigation of Dynamic Behaviour | 135 | 159 | yes | Heading reads "Parametric Investigation of Seismic Behaviour"; the TOC says "Dynamic Behaviour". Page agrees. |
| 5.4.1 | Effect of uniform connector shear stiffness | 137 | 161 | yes |  |
| 5.4.1.1 | Overall structural response | 138 | 162 | yes |  |
| 5.4.1.2 | Forces in connectors | 141 | 165 | yes |  |
| 5.4.1.3 | Stresses in horizontal joints | 142 | 166 | yes |  |
| 5.4.1.4 | Final remarks | 144 | 168 | yes |  |
| 5.4.2 | Effect of irregular distribution of connector shear stiffness, including monolithic storeys | 146 | 170 | yes |  |
| 5.4.2.1 | Non-uniform distribution of connector stiffness | 147 | 171 | yes |  |
| 5.4.2.2 | Monolithic storeys | 148 | 172 | yes |  |
| 5.4.2.3 | Connector forces in structures with monolithic storeys | 151 | 175 | yes |  |
| 5.4.2.4 | Transition in stiffness | 152 | 176 | yes |  |
| 5.4.3 | Effect of missing panels | 154 | 178 | yes |  |
| 5.4.3.1 | Connector forces | 156 | 180 | yes |  |
| 5.4.3.2 | Final remarks | 158 | 182 | yes |  |
| 5.4.4 | Asymmetric floor mass distribution | 158 | 182 | yes |  |
| 5.4.5 | Connector axial stiffness | 160 | 184 | yes |  |
| 5.4.6 | Comparison with code static loading | 162 | 186 | yes |  |
| 5.4.7 | Extension to non linear analysis | 167 | 191 | yes |  |
| 5.5 | Summary of Results | 170 | 194 | yes |  |

**Disagreements.** Wording only. No page disagrees.

1. **Section 5.4 title.** The table of contents (printed vi) says "Parametric Investigation of
   Dynamic Behaviour". The heading on printed page 135 (index 159) says "PARAMETRIC
   INVESTIGATION OF SEISMIC BEHAVIOUR". The author changed the heading and did not update the
   table of contents. Explained, not fixed.
2. **Chapter V title.** The table of contents (printed vi) says "SEISMIC BEHAVIOUR OF A 12-STOREY
   PRECAST PANEL STRUCTURE". The chapter title on printed page 116 (index 140) ends "PRECAST PANEL
   SHEAR WALL". Same cause. This is a chapter-level entry, found while checking 5.1. The digitized
   chapter file should keep the title as it appears on the chapter page.
3. **Letter case only.** The table of contents prints "Connector forces in structures with
   monolithic storeys" for 5.4.2.3; the heading on printed page 151 reads "Connector Forces in
   Structures With Monolithic Storeys". The table of contents also uses sentence case for many
   sub-section titles that the pages put in title case; only this one is noted.

Scan damage that does not count as a disagreement: the leading digit of the section 3.2
heading (printed 36), of 3.6 (printed 58) and of 4.1 (printed 74) is faint or lost in specks,
and the "SUMMARY" heading of 4.4 (printed 91) has a blot over its last letters. Each is still
readable as the cited section, and the page number matches.

## Oddities

- **Printed page 232 is missing.** Index 257 is printed 231 (references [57] to [64]); index
  258 is printed 233 (starting at [74]). Printed 232 would hold references [65] to [73]. The
  scan has no such page, so nine references are absent from the scan itself.
- **The "91 to 116 gap" is a table-of-contents gap, not a numbering gap.** Section 4.4 is at
  page 91 and Chapter V at 116, because pages 92 to 115 are the figures and tables of Chapter IV
  and carry no section heading. Printed numbers run 91, 92, ..., 115, 116 without a break
  (indices 114 to 140, with the Chapter V divider at 139).
- **The offset is not one fixed number.** It grows from 20 to 30, rising by one at each divider
  page. Chapter V starts with offset 24, so `index = printed + 20` is wrong from page 11 on.
- **The front matter lists i to xv.** The thesis table of contents does not cite xvi.
- **Appendices A to D each have their own divider**; the roadmap's single row for all four
  spans indices 265 to 312.
