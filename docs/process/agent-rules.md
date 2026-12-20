---
title: Rules for AI agents
decision: confirmed
updated: 2026-12-17
---

# Rules for AI agents

> Up: [Process](README.md) · Related: [Docs conventions](docs-conventions.md), [How we work](how-we-work.md)

1. **The docs are the source of truth.** Answer from `docs/` and `openspec/`, not by guessing from code. If code and docs disagree, stop and report it.
2. **Never invent information.** Mark your own ideas `[PROPOSED]` and ask. Put unknowns in [open-questions.md](../open-questions.md). Never set `[CONFIRMED]` yourself.
3. **Keep docs in step with the code.** A task isn't done until its spec, its docs and its dev status are updated ([conventions](docs-conventions.md)).
4. **Read from the top down.** Start at [docs/README.md](../README.md) and follow links only as deep as your task needs.
5. **Check the [checkpoints](../plan/checkpoints.md)** at the start of each session, and tell the PM when a trigger has happened.
6. **Coding rules:** spec-driven plus TDD (tests from the spec first), Ponytail, Karpathy guidelines ([how we work](how-we-work.md)).
