# OpenSpec: module behaviour specs

> Up: [README](../README.md) · Related: [docs map](../docs/README.md), [how we work](../docs/process/how-we-work.md)

## How this differs from docs/

| | `docs/` | `openspec/` |
|---|---|---|
| Answers | What we're building, why, and how it fits together | Exactly how each module behaves |
| Mirrors | Product, decisions and the plan | **The code**: each spec describes what the code does |
| Changes by | Editing the doc after approval | An OpenSpec change: propose → apply → archive |

## Layout

- `specs/<module>/spec.md`: current behaviour of each module. No specs exist yet.
- `changes/<change-name>/`: work in progress (proposal, design, tasks, spec changes).
- `changes/archive/`: finished changes.

Each spec links back to the related docs (product, decisions, architecture), and each of those docs links to its spec, so you can navigate both ways.
