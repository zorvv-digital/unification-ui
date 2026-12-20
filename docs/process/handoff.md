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
- Commit only when the PM asks. Push via a feature branch, then merge to main.
- **Name the feature** on every item and question.

## Workflow (`[CONFIRMED]` 2026-12-21)
1. Pick one feature. List its parts (one line each): ✅ already confirmed + new items with a recommendation. Say what's out of scope.
2. PM answers ("ok" or per item). Ask about anything unclear; no silent guesses. The PM must understand every detail because the team will ask.
3. Record confirmed facts in docs: `docs/product/features/<feature>.md`, `docs/decisions/NNNN-*.md` (+ decisions/README.md). Remove answered items from open-questions.md.
4. Only then finalize the OpenSpec change from the confirmed list (rules in [openspec/config.yaml](../../openspec/config.yaml)): terse; small invented details marked `[PROPOSED]` in "Values to confirm". Task owners `TBD`.
5. `openspec validate <name> --strict`, update [spec-plan.md](../plan/spec-plan.md), run a docs link check. Next feature.
- Later: tasks are exported to Excel, devs pick them, TDD (red/green locally, the same tests in CI).

## State (2026-12-21)
- Confirmed: decisions 0001–0011 (Supabase auth/DB, Render or AWS, Brevo email, LLM structured outputs). Features: [signup](../product/features/signup.md), [login](../product/features/login.md), [team](../product/features/team.md) (partial).
- **Raw drafts** exist for ALL specs in `openspec/changes/` (written by parallel agents, before the PM confirmed feature lists). Use them as raw material only; rewrite each from its confirmed feature list.
- Waiting on the PM (Login & signup / Business settings / Team page):
  - a. Supabase auth emails (verify, reset) through Brevo SMTP? Rec: yes (Supabase's built-in mailer is rate-limited).
  - b. Business settings: also edit the business name? Rec: yes (keep minimal).
  - c. One salesperson in 2 businesses → one Google login + switcher. Rec: yes.
  - d. Invite email ≠ Google account email → block. Rec: yes.
  - e. Removed member's chats → unassigned. Rec: yes.
  - f. Restored member → old permissions back, not old chats. Rec: yes.
  - g. No decline button; invites expire in 7 days or the admin cancels. Rec: yes.
- Next: finalize the identity-and-access spec, then the next feature list (Meta channel connection).
- Also pending: setup-foundation D10–D14; spec-plan placements (open-questions.md); P4 Standard plan limits and P11 upgrade contact (plans-and-usage).
