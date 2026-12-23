---
title: Spec plan
decision: mixed
updated: 2026-12-21
---

# Spec plan

> Up: [Plan](README.md) · Related: [How we work](../process/how-we-work.md), [Features](../product/features/README.md), [Team](team.md)

- `[CONFIRMED]` The **whole application is specced before development starts**, down to every small point. Development starts after that, and changes that come up later are adapted through OpenSpec.
- `[CONFIRMED]` Deadline: all specs ready within 2 days, for a **Saturday, December 19, 2026** start.

## The specs (one OpenSpec change each, in build order)

`[CONFIRMED]` The list, the order and the owners. Owners follow the feature-wise split: related features go to the same person, to keep dependencies between people low.

| # | OpenSpec change | Covers | Depends on | Owner | Spec status |
|---|---|---|---|---|---|
| 1 | `setup-foundation` | Repo, both apps, Postgres, Docker + direct run, tests, CI, ports, job queue, SSE | none | Libin | drafted, awaiting review |
| 2 | `identity-and-access` | Signup/login, **self signup** (`[PROPOSED]` here), businesses, admin creates sales accounts, rules R1–R9, business switcher | 1 | Libin | Signup drafted; Login decided, spec in progress |
| 3 | `meta-channel-connection` | Connect WhatsApp (incl. **Coexistence**), Instagram and Messenger, tokens, webhooks, disconnect, step-by-step Meta guide | 1, 2 | Ahmed | not-started |
| 4 | `unified-inbox` | Chats and messages, media, 24-hour window, assign/claim, filters, live updates, per-platform chat UI, **quick replies** (`[PROPOSED]` here) | 3 | Ahmed | not-started |
| 5 | `contacts` | Contacts (from channels only), our own contact ID, custom fields (for example birthday), opt-in, create new contact | 3 | Ahmed | not-started |
| 6 | `ai-agent-runtime` | One agent per business, config, LLM provider per business, reply pipeline, AI switches, **AI active hours** (`[PROPOSED]` here), handover | 4 | Akshaj | not-started |
| 7 | `agent-connectors` | Products catalog, files library, instructions (FAQ) | 6 | Akshaj | not-started |
| 8 | `playground` | Builder agent, test chat, playbook, publishing | 6, 7 | Akshaj | not-started |
| 9 | `tagging` | Tags, defaults, classifier | 5, 6 | Akshaj | not-started |
| 10 | `campaigns` | WhatsApp templates (created in our app), audiences, variables, test send, scheduling, birthday rule, results | 3, 5 | Ahmed | not-started |
| 11 | `plans-and-usage` | Allowances, usage records (billing parked) | 2 | Libin | not-started |
| 12 | `multi-business-overview` | **Overview page (basic reports)** for one business. The cards-across-businesses page is dropped from v1; the draft must be rewritten | 2, 4, 6 | Libin | not-started |
| 13 | `platform-ops` | Audit log, PWA push notifications, data deletion callback, monitoring | 2 | Libin | not-started |
| 14 | `platform-admin` `[PROPOSED]` | Our admin panel: all businesses, plans, block or unblock | 2, 11 | Libin | not-started |

## What every spec contains (no room for confusion)

`[CONFIRMED]` These rules are also set in [openspec/config.yaml](../../openspec/config.yaml), so OpenSpec applies them.

| OpenSpec file | Must answer |
|---|---|
| `proposal.md` | **Why** we're building it, what's in and out, and links to the docs |
| `specs/.../spec.md` | **What** the system does: every requirement with WHEN/THEN scenarios. Each scenario becomes a test. |
| `design.md` | **How**: data tables, API endpoints, screens and states, background jobs, errors and edge cases, security (business isolation), **manual steps**, and **steps for the AI coding assistant** |
| `tasks.md` | Small tasks, each with an owner, estimate, dependencies and its tests first. Exported to the team's Excel sheet. |
