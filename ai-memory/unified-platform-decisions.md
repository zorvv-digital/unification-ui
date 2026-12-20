---
name: unified-platform-decisions
description: "Stack, process and product decisions for Unified Platform (updated 2026-12-17); the Meta integration is the main unknown"
metadata:
  node_type: memory
  type: project
  originSessionId: 2d2d3dda-4d5f-4665-b3cd-1e2c01c03bc5
  modified: 2026-12-17T09:24:07.886Z
---

Decisions as of 2026-12-17 (the user handed many of them to me to decide, but challenges them, so back each one with research):
- Stack: Python FastAPI, Postgres only (Procrastinate for jobs and scheduling; no Redis or Celery at the start), Next.js. Cost matters more than scale at launch, but nothing should block scaling later: put the queue, realtime and agent runtime behind our own interfaces.
- Agent harness: CONFIRMED Agno on 2026-12-17 (user said pick the easier one; no comparison test). Earlier notes: The user leans towards Hermes (Nous) because it is skills- and instruction-first. My research says Hermes is a personal agent: git-installed, SQLite and file-based state per profile, self-editing skills. Agno supports the same SKILL.md format, uses Postgres and embeds in FastAPI. Plan: run a short spike comparing both, store instructions in our own DB in SKILL.md format, and put the harness behind an AgentRuntime interface so it can be swapped.
- Roles: permission-based RBAC (not hard-coded roles). Defaults are Owner/Admin (sets the rules) and Sales (sees chats, follows up manually, limited by the admin). More roles will come.
- Pricing: undecided. Start with an annual plan plus feature limits, but build plans, entitlements and usage metering so credits or pay-as-you-go can be swapped in later.
- Channels: Meta only (WhatsApp, Instagram, Messenger). Email is out.
- AI to human handover: the agent decides, based on instructions. Handed-over chats get a visible "Handed over by AI" marker and reason in the inbox list, separate from ordinary enquiries.
- Sales playbook: a first-class feature. Each business sets up its playbook (stages, files, rules) in the playground and trains the AI there.
- Contacts: WhatsApp now sends business-scoped user IDs (BSUID) and may omit the phone number, so the contact model is keyed by channel identity and the phone is optional. Merging: deterministic links via a wa.me referral code, plus phone or email the customer shares, plus manual merge.
- 2026-12-17 update: the Meta app is APPROVED, so development starts directly. No Superpowers: OpenSpec only (spec → tasks → Excel sheet → developers pick tasks). TDD is mainly local red/green; CI reuses the tests. No cross-channel contact linking. Hosting is decided at deployment time (AWS, Azure or other). Team: Ashwin (the user, PM), Libin, Ahmed, Akshaj; split by feature, all full-stack.
- Process: agile, not waterfall. OpenSpec change proposals, TDD, and Ponytail and Karpathy as mandatory rules. Each task states its manual steps, its AI steps and an explain-back, so developers understand what they built.
- Meta compliance is critical: rule violations get customer accounts banned. Track Meta policy and changelog updates.

- Context (2026-12-17): UAE market (Arabic and English chats, AED, Asia/Dubai). Single VPS. 4 developers, but the PM/architect (the user) mostly does PM work at the start. PWA only, no native app. LLM behind a port and adapter. One user can manage several businesses (all-businesses view). For Meta account help, contact Verde.
- Deadline: development finished within about one month of 2026-12-17. Meta approvals are the critical path and start on day 1.
- Repo: the SAME repo (d:\New folder\unification-ui), not a new one. Demo code is parked in archive/demo/. Project knowledge lives in docs/ (map at docs/README.md, decisions in docs/decisions/, unknowns in docs/open-questions.md), with a fresh openspec/, AGENTS.md as the rules for all agents, and CLAUDE.md importing AGENTS.md. The repo docs are now the source of truth for which items are confirmed and which are proposed; this memory file may be out of date.

**Why:** The user knows CRUD apps well. The Meta integration is a black box to them. One developer will own the Meta integration and needs a full guide for our exact setup (Verde's Tech Provider app, with Zorv as developer).
**How to apply:** Research before recommending anything and cite sources. See [[unified-platform-overview]] and [[user-language-and-role]].
- 2026-12-21 update: Auth = Supabase Auth (Google + email/password only; same email = same account). Database = Supabase Postgres (cloud) for now, may move later, so used as plain Postgres via SQLAlchemy/Alembic and auth sits behind an AuthProvider port. App hosting = Render or AWS. Working page by page (Signup done; next Login). See docs/decisions/0008.
