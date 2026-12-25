---
name: unified-platform-decisions
description: "Key decisions for Unified Platform as of 2026-12-25 and where the full list lives (docs/ wins over this file)"
metadata:
  type: project
---

The repo docs are the source of truth: `docs/README.md`, `docs/decisions/`, `docs/product/features/`, `openspec/changes/`. Short version as of 2026-12-25:

- Stack: Python 3.13 + FastAPI, Next.js PWA (Node 24), Postgres 17, Procrastinate queue in Postgres; no Redis. One backend server: background jobs and live updates run inside it (user rejected LISTEN/NOTIFY and a separate worker as over-engineering). openapi-fetch, separate local test database.
- Login: Supabase Auth (Google + email/password); Supabase Postgres used as plain Postgres. Brevo for emails. Hosting (Render or AWS) decided at deployment.
- Agents: Agno behind our own port. LLM JSON only through structured outputs. The developer who builds the AI owns the prompt and handover reasons.
- One owner (admin) per business; salespeople with per-person permissions. Contacts are never merged across channels.
- Meta: WhatsApp phone app + our app on one number is a must (never cut). Channels page, disconnect rules and a "Delete your data" page confirmed.
- v1 = all features including Meta; English UI; UAE market. No payments.
- Milestones: 1 the app itself with test messages, built by Claude Duet (`docs/plan/milestone-1.md`); 2 Meta connection; then AI; then campaigns and launch.
- Process: OpenSpec specs → tasks → Excel sheet; TDD. Push through a feature branch, then merge to main, only when the user asks.

**Why:** an older version of this file listed ideas that were later dropped (contact merging, annual pricing, a separate worker), which could mislead a new agent.
**How to apply:** use it for orientation only, then read the docs. See [[unified-platform-overview]], [[milestone-tasks-per-company]].
