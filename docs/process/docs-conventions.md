---
title: Docs conventions
decision: confirmed
updated: 2026-12-17
---

# Docs conventions

> Up: [Process](README.md) · Related: [Agent rules](agent-rules.md)

## One entry point, read from the top down

`[CONFIRMED]` Every reader, human or AI, starts at [docs/README.md](../README.md). Each level is short, summarises its area and links one level deeper, and each level down has more detail:

| Level | File | Holds |
|---|---|---|
| 1 | `docs/README.md` | One line per area |
| 2 | `<area>/README.md` | A short summary of the area plus an index table |
| 3 | `<area>/<topic>.md` | One topic, kept short |
| 4 | `<area>/<topic>/...` | Deeper detail, only when a topic outgrows one short file |

Keep files short. When a file grows long, split it and move it one level down.

## Status: two markers

**Decision status:** has it been agreed?

| Marker | Meaning |
|---|---|
| `[CONFIRMED]` | The project owner said or approved it. Only the owner can make something confirmed. |
| `[PROPOSED]` | A suggestion waiting for the owner's OK. |
| `[OPEN]` | Unknown. Also listed in [open-questions.md](../open-questions.md). |

**Development status:** has it been built? Used for features and modules.

| Marker | Meaning |
|---|---|
| `not-started` | Nothing built yet |
| `specced` | The OpenSpec spec is approved and ready to build |
| `in-progress` | Being built |
| `done` | Built, tested, and the docs match the code |
| `blocked` | Waiting on something; the file says what |

Every file's frontmatter carries both:

```yaml
---
title: Short title
decision: confirmed | proposed | open | mixed
dev: not-started | specced | in-progress | done | blocked   # features/modules only
updated: YYYY-MM-DD
---
```

Index tables in each README show both columns, so you can see where an area stands without opening its files.

## Linking rules

1. Each file's first line is navigation: `> Up: [Parent](README.md) · Related: [...]`.
2. Use relative links only. Link to a section with `#anchor`.
3. Write each fact once and link to it everywhere else.
4. Link both ways. If A depends on B, B lists A under "Related".
5. Research facts live in [research/](../research/README.md) with their sources. Other docs link to them instead of repeating them.
6. File names use lowercase kebab-case. Decision files are numbered `NNNN-name.md`.
