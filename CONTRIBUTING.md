# Contributing

`super-element` digitizes a 1978 thesis. Read [AGENTS.md](AGENTS.md) first: it holds the
conventions, the local checks and the squash-merge rule.

- Open an issue to ask for work. Accepted issues become rows in
  [super-element-backlog.md](super-element-backlog.md).
- Every PR body ends with a `Closes:` line naming the row it finishes, such as
  `Closes: SE-12`, or `Closes: none, <reason>`, such as `Closes: none, a docs fix that finishes
  no row`. Keep that line in the squash commit body.
- Only the maintainer's backlog-sync PRs, titled `chore(backlog):`, edit the three backlog
  files (`super-element-backlog.md`, `super-element-archive.md`, `super-element-notes.md`).
  A contributor's PR never does, whatever its title.
- Install the local checks once per clone:
  `pre-commit install --hook-type pre-commit --hook-type pre-push`.
