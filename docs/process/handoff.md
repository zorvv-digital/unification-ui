---
title: Session handoff (resume here)
decision: confirmed
updated: 2026-12-21
---

# Session handoff

> Up: [Process](README.md) · Related: [Open questions](../open-questions.md), [Spec plan](../plan/spec-plan.md)

For any AI harness continuing this work. Read this file, then [AGENTS.md](../../AGENTS.md). **Update the "State" section at the end of every session.**

## Who / how to talk
- PM/architect: Ashwin (they/them). Dictates in Malayalam by voice → **reply in English, short** (one line per item, details on request).
- Team: Ashwin, Libin, Ahmed, Akshaj (all full-stack, split by feature). Dev started 2026-12-19, ~1 month.

## Hard rules
- **PM makes every decision, even small ones.** The AI proposes (options + recommendation), the PM decides. Never spec/scope without approval.
- Markers: `[CONFIRMED]` = PM said it. `[PROPOSED]` = AI idea. `[OPEN]` = unknown → [open-questions.md](../open-questions.md).
- Discuss real technical depth (data, API request/response JSON, DB tables, logic). No high-level fluff.
- Specs are read by AI → **terse**: bullets, tables, JSON. No prose.
- Commit only when the PM asks (nothing is committed yet).

## Workflow (fast process, `[CONFIRMED]` 2026-12-21)
- Spec per **feature**, not per page. AI drafts the full spec at once using its own recommendations, marked `[PROPOSED]`.
- PM sees **one question table per feature**: every point the AI was unsure about, as a question with options and a recommendation (important ones first, then technical). No silent guesses: the PM must understand every detail because the team will ask. "ok" = accept all; "B: X" = change one row. Accepted rows become `[CONFIRMED]` in docs + spec.
- Task owners are assigned later (`TBD` in tasks.md).
- Features are drafted in parallel by background agents.

## Old workflow (page by page, used for Signup/Login)
1. Pick one page (e.g. `/login`).
2. AI presents: UI sketch, data needed, API endpoints + JSON, DB tables/columns, business logic, errors, then a **decisions table** (# · question · recommendation).
3. PM answers ("all as recommended" or changes).
4. Record confirmed facts in docs: `docs/decisions/NNNN-*.md` (+ log in decisions/README.md) and `docs/product/features/<feature>.md`. Remove answered items from open-questions.md.
5. Write/extend the OpenSpec change for that feature (`openspec new change <name>`; rules in [openspec/config.yaml](../../openspec/config.yaml)): proposal, specs (WHEN/THEN), design (fixed sections), tasks (owner, ≤4h, depends-on, tests first). Invented details are marked `[PROPOSED]` in a "Values to confirm" table.
6. `openspec validate <name> --strict`, then update the status in [spec-plan.md](../plan/spec-plan.md) and run a docs link check.
7. PM reviews the PROPOSED values → mark confirmed. Next page.
- Later: tasks are exported to Excel, devs pick them, TDD (red/green locally, the same tests in CI).

## State (2026-12-21)
- Done: high-level decisions ([decisions/](../decisions/README.md) 0001–0009). Signup confirmed ([signup.md](../product/features/signup.md)); Login decisions confirmed ([login.md](../product/features/login.md)). Signup spec drafted at `openspec/changes/identity-and-access/`.
- Waiting on the PM:
  - Signup spec: 17 PROPOSED values (table at the end of identity-and-access/design.md). Recommended Supabase region: Mumbai.
  - setup-foundation D10–D14 + values; spec-plan placements + spec 14 `platform-admin` (see open-questions.md).
- In progress: Login being added to identity-and-access; specs 3–14 being drafted in parallel (fast process). Next: PM reviews one table per feature.
