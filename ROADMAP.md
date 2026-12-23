# ROADMAP

This project turns the thesis into Markdown that can be read, searched and checked against the scan,
then builds on it. What is open, in what order, is in
[super-element-backlog.md](super-element-backlog.md).

## The thesis as Markdown

Every chapter becomes a file in `thesis/`, with its text, equations, tables and figures as printed.
`python tools/validate.py` compares each file with the scan and lists any file still to come.

| File | Content | Printed pp. |
|---|---|---|
| `00-front-matter.md` | Title, abstract, acknowledgements (+ lists, TOC) | i–xv |
| `01-introduction.md` | Ch I — Introduction | 1–10 |
| `02-equilibrium-equations.md` | Ch II — Substructuring equations | 11–33 |
| `03-panel-super-element.md` | Ch III — Development of a panel super element | 34–73 |
| `04-applications.md` | Ch IV — Applications using panel elements | 74–115 |
| `05-seismic-12-storey.md` | Ch V — Seismic behaviour, 12-storey structure | 116–220 |
| `06-summary.md` | Ch VI — Summary & concluding remarks | 221–224 |
| `07-references.md` · `08-notation.md` | References, Notation | 225–238 |
| `09…12-appendix-a–d.md` | Appendices A–C, **D = FORTRAN `SUBROUTINE PANEL`** | 239–end |

## Later

- **The FORTRAN:** keep `SUBROUTINE PANEL` (Appendix D) exactly as printed, then find out whether it
  builds and runs under a modern Fortran compiler.
- **Modern port:** write the program again in a modern language, not chosen yet.
- **Demo apps:** interactive demos of the technique (seed: `examples/Panel-Super-Element-1978.html`).
- **Website:** publish the digitized thesis as web pages.
