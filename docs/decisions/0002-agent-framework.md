---
title: "0002: Agent framework"
decision: confirmed
updated: 2026-12-17
---

# 0002: Agent framework

> Up: [Decisions](README.md) · Related: [Research: agent frameworks](../research/agent-frameworks.md), [AI agents](../product/features/ai-agents.md), [Ports](../architecture/ports.md)

- `[CONFIRMED]` Use whichever framework is **easier for our scenario**. Per the research, that's **Agno**: it is multi-tenant-friendly, stores data in Postgres, runs inside FastAPI and supports `SKILL.md` skills. Hermes is built as a personal, single-user agent.
- `[CONFIRMED]` No comparison test. Start generic and fine-tune later.
- `[CONFIRMED]` It sits behind the AgentRuntime port, so it can be swapped later.
- `[PROPOSED]` Instructions are stored in our own database in `SKILL.md` format.
