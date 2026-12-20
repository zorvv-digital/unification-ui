---
title: AI sales agents
decision: confirmed
dev: not-started
updated: 2026-12-17
---

# AI sales agents

> Up: [Features](README.md) · Related: [Playbook](playbook.md), [Playground](playground.md), [Connectors](connectors.md), [0002 agent framework](../../decisions/0002-agent-framework.md)

- `[CONFIRMED]` v1: **one agent per business**.
- `[CONFIRMED]` Agents reply to customers like a **salesperson who converts leads into customers**.
- `[CONFIRMED]` The agent config (prompt and so on) is stored in the database as JSON/JSONB, and agents run from it.
- `[CONFIRMED]` **Instructions** work like skills: the business writes them, and the agent decides when to read each one ([instructions connector](connectors.md#instructions-connector)).
- `[CONFIRMED]` Agents think and act from instructions, with as little control written in code as possible.
- `[CONFIRMED]` Framework: Agno ([0002](../../decisions/0002-agent-framework.md)). LLM provider configurable per business ([0003](../../decisions/0003-llm-provider.md)).
