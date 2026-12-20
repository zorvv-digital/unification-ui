---
title: How we work
decision: mixed
updated: 2026-12-17
---

# How we work

> Up: [Process](README.md) · Related: [Docs conventions](docs-conventions.md), [Plan](../plan/README.md), [openspec/](../../openspec/README.md)

## Method

- `[CONFIRMED]` **Agile, not waterfall.** The plan must adapt to changes at any point, so every decision is made in a way that can change later.
- `[CONFIRMED]` **Spec-driven development plus TDD.** Humans control the specs, and AI coding assistants write the code.
- `[CONFIRMED]` The PM/architect writes detailed specs, splits them into tasks and assigns them to developers. Developers build. They don't make major design decisions.
- `[CONFIRMED]` Developers must understand what they build and how it fits into the system. Vibe coding without that understanding is not acceptable.
- `[CONFIRMED]` Each task gives the developer both the **manual steps** and the **steps for the AI coding assistant**.
- `[CONFIRMED]` Developers send a daily update to the PM.

## Tools

- `[CONFIRMED]` **OpenSpec** in the repo, so every change is visible to the whole team ([openspec/](../../openspec/README.md)).
- `[CONFIRMED]` **Ponytail** is used by everyone when coding.
- `[CONFIRMED]` **Karpathy coding guidelines** are followed by everyone.
- `[CONFIRMED]` Both skills are installed in the repo (`.claude/skills/`, `.agents/skills/`), so every teammate gets them.
- `[CONFIRMED]` The team uses Claude Code, Antigravity and Codex. All of them read [AGENTS.md](../../AGENTS.md).

## Change flow

`[CONFIRMED]` OpenSpec only (no Superpowers):
1. The PM writes the full spec in OpenSpec. It must be **detailed, with no room for confusion**: what to build, why, and how.
2. The spec is split into tasks inside OpenSpec.
3. The tasks are exported to an **Excel sheet** and sent to the team.
4. Each developer picks tasks from the sheet, reads the spec and builds.
5. TDD while building: each spec scenario becomes a test, red then green, and the whole suite is run locally so nothing else breaks. The same tests run in CI later.
6. Update the spec, docs and dev status, then archive the change.

## Task card

`[CONFIRMED]` Each task contains:
- goal;
- spec link;
- decisions already made;
- manual steps;
- AI-assistant steps;
- tests to write first;
- acceptance check;
- **explain-back** (5 lines on how the piece fits the system).

## Definition of done

`[CONFIRMED]`
- Tests pass.
- Spec and docs are updated.
- A test proves one workspace can't see another workspace's data.
- The explain-back is written.
- One other developer has reviewed it.

## Fast spec process

`[CONFIRMED]` 2026-12-21: specs are drafted per feature by AI with its recommendations marked `[PROPOSED]`; the PM reviews one short decision table per feature. Details: [handoff.md](handoff.md#workflow-fast-process-confirmed-2026-12-21).
