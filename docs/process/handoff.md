---
title: Session handoff (resume here)
decision: confirmed
updated: 2026-12-21
---

# Session handoff

> Up: [Process](README.md) · Related: [Open questions](../open-questions.md), [Spec plan](../plan/spec-plan.md)

For any AI harness continuing this work. Read this file, then [AGENTS.md](../../AGENTS.md) and the AI memory in [ai-memory/](../../ai-memory/README.md). **Update the "State" section at the end of every session.**

## Who / how to talk
- PM/architect: Ashwin (they/them). Dictates in Malayalam by voice → **reply in English, short** (one line per item, details on request).
- Team: Ashwin, Libin, Ahmed, Akshaj (all full-stack, split by feature). Dev started 2026-12-19, ~1 month.

## Hard rules
- **PM makes every decision, even small ones.** The AI proposes (options + recommendation), the PM decides. Never spec/scope without approval.
- Markers: `[CONFIRMED]` = PM said it. `[PROPOSED]` = AI idea. `[OPEN]` = unknown → [open-questions.md](../open-questions.md).
- Discuss real technical depth (data, API request/response JSON, DB tables, logic). No high-level fluff.
- Specs are read by AI → **terse**: bullets, tables, JSON. No prose.
- Commit only when the PM asks. Push via a feature branch, then merge to main. (Claude Duet building milestone 1: [its own Git rules](../plan/milestone-1.md#rules-for-every-agent).)
- **Name the feature** on every item and question.

## Workflow (`[CONFIRMED]` 2026-12-21)
1. Pick one feature. List its parts (one line each): ✅ already confirmed + new items with a recommendation. Say what's out of scope.
2. PM answers ("ok" or per item). Ask about anything unclear; no silent guesses. The PM must understand every detail because the team will ask.
3. Record confirmed facts in docs: `docs/product/features/<feature>.md`, `docs/decisions/NNNN-*.md` (+ decisions/README.md). Remove answered items from open-questions.md.
4. Only then finalize the OpenSpec change from the confirmed list (rules in [openspec/config.yaml](../../openspec/config.yaml)): terse; small invented details marked `[PROPOSED]` in "Values to confirm". Task owners `TBD`.
5. `openspec validate <name> --strict`, update [spec-plan.md](../plan/spec-plan.md), run a docs link check. Next feature.
- Later: tasks are exported to Excel, devs pick them, TDD (red/green locally, the same tests in CI).

## State (2026-12-24)
- **⚠ IMPORTANT, remind the PM when they return:** Instagram/Messenger reply limit. AI + team within 24 h of the customer's last message; 24 h to 7 days only a person typing (needs Meta App Review); after that, wait for the customer. Still open: "Reply with AI" draft button in that period ([inbox](../product/features/unified-inbox.md), [open questions](../open-questions.md)).
- v1 = ALL discussed features incl. Meta ([0012](../decisions/0012-v1-speed-and-language.md)). Keep everything SIMPLE.
- Feature lists confirmed (docs/product/features): signup, login, business settings, team, playground, unified inbox, offers, AI agent & controls, contacts (partial). Research: [sales-agent-prompt](../research/sales-agent-prompt.md), [ai-switch-rules](../research/ai-switch-rules.md).
- All features except Meta are planned and confirmed (2026-12-24). 12 specs rewritten from the confirmed docs, all pass `--strict`.
- (2026-12-25) The team designs all screens; Duet does backend, APIs and the hooks. Both use [Screens and their APIs](../plan/screens-and-apis.md). People new to the project start with [The product explained](../product/explained.md).
- **Next with the PM:** milestone 1 goes to Claude Duet ([build plan](../plan/milestone-1.md)); then owners, the items in [open-questions](../open-questions.md).
- The AI prompt and the handover reasons belong to the developer who builds `ai-agent-runtime`; don't ask the PM to review them.
- When making milestones: assign tasks per company, Verde, Zorvv, Seven Sky ([roadmap](../plan/roadmap.md)). Seven Sky gives the UAE test number.
- Task sheet: [tasks.xlsx](../plan/tasks.xlsx) (195 tasks), made by `scripts/export_tasks.py`. All features are marked "Ready". Milestone 1 owners set 2026-12-25 ([team](../plan/team-start.md)); later milestones not yet.
