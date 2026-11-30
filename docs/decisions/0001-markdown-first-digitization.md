# 0001 — Markdown-first digitization

**Status:** Accepted (2026-06)

## Context

The source is a 313-page scanned, typewritten 1978 thesis with no text layer: prose, matrix
equations, tables, finite-element diagrams, and a FORTRAN listing. Downstream goals — a modern
code port, demo apps, a website — all need the content in a usable form first. Candidate master
formats: a searchable PDF (still visually an image), LaTeX (a full re-typeset — heavy), Word
(binary, poor diffs), or Markdown.

## Decision

We will make a **Markdown master** the single source of truth — one file per chapter under
`thesis/`, with `pandoc` generating delivery formats (PDF / DOCX / HTML / EPUB). Content rules:

- prose → Markdown text;
- equations → inline LaTeX (ambiguous ones → PNG crop);
- figures and tables → PNG ground-truth crops, with live numeric tables alongside, and
  finite-element diagrams lifted to structured JSON (+ generated SVG);
- the FORTRAN listing → a fenced code block, verbatim.

Everything downstream is built from this master.

## Consequences

- Plain-text, diffable, lock-in-free, and convertible to any delivery format.
- The structured FE models (JSON) are solver/AI-ready, not trapped in pixels — they seed the
  future code port and demos.
- Markdown can't auto-number equations/figures the way LaTeX does; acceptable for a faithful
  reading/preservation copy. A full LaTeX re-typeset remains possible later, from this master.
- Each derived artifact (transcribed text, structured model) must be verified against its
  ground-truth scan; we track this with `verified: false` until checked, and a validation
  system is planned (see `ROADMAP.md`).
