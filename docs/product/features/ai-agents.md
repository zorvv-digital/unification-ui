---
title: AI sales agents
decision: confirmed
dev: not-started
updated: 2026-12-23
---

# AI sales agents

> Up: [Features](README.md) · Related: [Playbook](playbook.md), [Playground](playground.md), [Connectors](connectors.md), [0002 agent framework](../../decisions/0002-agent-framework.md)

- `[CONFIRMED]` v1: **one agent per business**.
- `[CONFIRMED]` Agents reply to customers like a **salesperson who converts leads into customers**.
- `[CONFIRMED]` The agent config (prompt and so on) is stored in the database as JSON/JSONB, and agents run from it.
- `[CONFIRMED]` **Instructions** work like skills: the business writes them, and the agent decides when to read each one ([instructions connector](connectors.md#instructions-connector)).
- `[CONFIRMED]` Agents think and act from instructions, with as little control written in code as possible.
- `[CONFIRMED]` Framework: Agno ([0002](../../decisions/0002-agent-framework.md)). LLM provider configurable per business ([0003](../../decisions/0003-llm-provider.md)).
- `[CONFIRMED]` The base sales-agent prompt is a **carefully crafted, research-based production prompt**, not a simple generic one.
- `[CONFIRMED]` Replies must feel **human**: short and concise chat messages, not long LLM-style text.
- `[CONFIRMED]` The agent **stays on the business's sales topic**: no general questions or off-topic help.
- `[CONFIRMED]` **Manipulation-proof**: strong guidelines so nobody can make the agent do or say something else (prompt injection).
- `[CONFIRMED]` Replies in the **customer's language** (not blocked); use a capable LLM.
- `[CONFIRMED]` May use a human-sounding name, but admits being an AI when sincerely asked; doesn't announce it otherwise.
- `[CONFIRMED]` Emojis allowed but **sparingly**: not in every message, never overused.
- `[CONFIRMED]` **Never states anything without proof.** Offers and discounts are confirmed only if they exist in the [Offers](offers.md) connector; never just because the customer asks.
- `[CONFIRMED]` Category advice related to the business's products is allowed.
- `[CONFIRMED]` No extra safety-check LLM call in v1. Max 300 characters per message, 2 messages per reply.
- `[CONFIRMED]` Never asks for card, Emirates ID or passport numbers.
- `[CONFIRMED]` Handover: the LLM calls a **handover tool**; the sales team gets an **alert**. Immediately when the customer asks for a person or is angry; when stuck, it first offers to connect them.
- `[CONFIRMED]` The base prompt comes from [the prompt research](../../research/sales-agent-prompt.md); the developer building this feature must read it.
- `[CONFIRMED]` Orders: the AI never confirms an order; it hands over to sales. Order systems (Shopify etc.) are not in v1.
- `[CONFIRMED]` We pay for the LLM (our keys).
- `[CONFIRMED]` **Images**: the AI reads them (vision-capable LLM).
- `[CONFIRMED]` **Voice notes**: received and passed to a **speech-to-text port** that has no provider yet. No output means no AI reply. Later, plug in an STT API; its text goes to the LLM marked as a voice message, and the AI replies normally.
- `[CONFIRMED]` **AI failure**: no message to the customer. The chat is **flagged** so the sales team sees it fast. The admin has a **Retry** button that re-runs all failed chats one by one through the job queue, respecting **configurable rate limits**.
- `[CONFIRMED]` **v1: no LLM credit limits**, unlimited use. **v2: a credit system based on tokens** (not messages), shown in the UI like ChatGPT does (a warning before it runs out, then buy more); playground use counts too. (Replaces the earlier "credits" line for v1.)
- `[CONFIRMED]` **Debug log** (what the AI did on each reply: tools, tokens, timing) is for **our developer team only**: stored like production systems do (DB with automatic cleanup), switched on/off via env config, **not shown in any UI in v1**. "Advanced analytics" for admins: later, not v1.
- `[CONFIRMED]` The **developer who builds this feature** writes, tests and tunes the prompt (2026-12-24). The PM doesn't review it.
