---
name: unified-platform-overview
description: Unified Platform (working name) product scope; the existing unification-ui repo is only a demo/reference and will not be used
metadata:
  node_type: memory
  type: project
  originSessionId: 2d2d3dda-4d5f-4665-b3cd-1e2c01c03bc5
  modified: 2026-12-17T08:18:14.125Z
---

"Unified Platform" (name not final) is a multi-tenant SaaS: a unified inbox that pulls leads and chats from WhatsApp, Instagram, Facebook Messenger, email and similar channels into one place.

Scope as described on 2026-12-17:
- Auto-tagging: users define tags with plain-language descriptions (for example, "Electronics: gadgets such as..."). A classifier (LLM or decision model) tags contacts or chats. Contacts are also grouped by source platform.
- Native chat experience matching each social platform.
- AI reply agents that act like a salesperson turning leads into customers. Built on an agent harness (Agno, Hermes-style). Agent config (prompt and so on) is stored as JSON/JSONB in the DB.
- Playground: the user chats with a "builder" meta-agent that reads the user's input and adjusts the reply agent's config.
- Instructions = user-created skills that the harness decides when to use.
- Connectors: external ones (Gmail, Shopify, ...) plus built-in ones, for example a products catalog managed inside the platform and exposed to agents as a tool.
- Auto-reply on/off at three levels: global, per platform, and per chat.
- Bulk messaging and broadcasts with templates, personalization, condition-based triggers (birthday offers), scheduling, and sending a test to a specific user before scheduling.
- UX quality is non-negotiable; research best-in-class UX.
- Meta business verification and Tech Provider status are done under Verde's business. Zorvv's account was added as a developer account (a Verde x Zorvv collaboration; spellings are as heard by voice). Credentials and placeholders must be swapped in properly.

**Why:** The current repo (d:\New folder\unification-ui) was a quick UI demo for the client. A new project will be built from scratch; keep the old one only as a side reference. Don't spend effort reading it.
**How to apply:** Work in spec-first mode: produce detailed, decided specs per module that can be handed to developers. See [[user-language-and-role]].
