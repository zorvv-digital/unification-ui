---
title: Spec plan
decision: mixed
updated: 2026-12-24
---

# Spec plan

> Up: [Plan](README.md) · Related: [How we work](../process/how-we-work.md), [Features](../product/features/README.md), [Team](team.md)

- `[CONFIRMED]` The **whole application is specced before development starts**, down to every small point. Development starts after that, and changes that come up later are adapted through OpenSpec.
- `[CONFIRMED]` Deadline: all specs ready within 2 days, for a **Saturday, December 19, 2026** start.

## The specs (one OpenSpec change each, in build order)

`[CONFIRMED]` The list, the order and the owners. Owners follow the feature-wise split: related features go to the same person, to keep dependencies between people low.

| # | OpenSpec change | Covers | Depends on | Owner | Spec status |
|---|---|---|---|---|---|
| 1 | `setup-foundation` | Repo, both apps, Postgres, Docker + direct run, tests, CI, ports, job queue, SSE | none | Libin | draft; waiting for 5 choices (D10–D14) |
| 2 | `identity-and-access` | Signup/login, self signup, businesses, admin creates sales accounts, permissions (R1–R10 + knowledge, offers, delete contacts), business switcher | 1 | Libin | written 2026-12-24 |
| 3 | `meta-channel-connection` | Connect WhatsApp (incl. **Coexistence**), Instagram and Messenger, tokens, webhooks, disconnect, step-by-step Meta guide | 1, 2 | Ahmed | draft; planning continues with the PM |
| 4 | `unified-inbox` | Chats and messages, media, 24-hour window, assign/claim, filters, live updates, per-platform chat UI, quick replies | 3 | Ahmed | written 2026-12-24 |
| 5 | `contacts` | Contacts (from channels only), our own contact ID, custom fields (for example birthday), opt-in, create new contact | 3 | Ahmed | written 2026-12-24 |
| 6 | `ai-agent-runtime` | One agent per business, config, LLM provider per business, reply pipeline, AI switches, AI active hours, handover | 4 | Akshaj | written 2026-12-24 |
| 7 | `agent-connectors` | Knowledge: products (+ CSV import), files, instructions, **offers** | 6 | Akshaj | written 2026-12-24 |
| 8 | `playground` | Playground chat, Report → builder changes the prompt, saved versions | 6, 7 | Akshaj | written 2026-12-24 |
| 9 | `tagging` | Tags, defaults, classifier | 5, 6 | Akshaj | written 2026-12-24 |
| 10 | `campaigns` | WhatsApp templates (created in our app), audiences, variables, test send, scheduling, birthday rule, results | 3, 5 | Ahmed | written 2026-12-24 |
| 11 | `plans-and-usage` | One standard plan, limits per business, usage records | 2 | Libin | written 2026-12-24 |
| 12 | `multi-business-overview` | **Overview page (basic reports)** for one business. The cards-across-businesses page is dropped from v1; folder name is historical | 2, 4, 6 | Libin | written 2026-12-24 |
| 13 | `platform-ops` | **Notifications** (four alerts). Audit log, monitoring and the data deletion callback are not discussed with the PM yet, so not specced | 2 | Libin | written 2026-12-24 |
| 14 | `platform-admin` | Our admin panel: all businesses, limits, block or unblock | 2, 11 | Libin | written 2026-12-24 |

Task sheet for the team: [tasks.xlsx](tasks.xlsx), one row per task. After changing any `tasks.md`, run `uv run --with openpyxl python scripts/export_tasks.py`; owners and statuses already typed in the sheet are kept.

## What every spec contains (no room for confusion)

`[CONFIRMED]` These rules are also set in [openspec/config.yaml](../../openspec/config.yaml), so OpenSpec applies them.

| OpenSpec file | Must answer |
|---|---|
| `proposal.md` | **Why** we're building it, what's in and out, and links to the docs |
| `specs/.../spec.md` | **What** the system does: every requirement with WHEN/THEN scenarios. Each scenario becomes a test. |
| `design.md` | **How**: data tables, API endpoints, screens and states, background jobs, errors and edge cases, security (business isolation), **manual steps**, and **steps for the AI coding assistant** |
| `tasks.md` | Small tasks, each with an owner, estimate, dependencies and its tests first. Exported to the team's Excel sheet. |
