---
title: Ports and adapters
decision: mixed
dev: done
updated: 2026-12-26
---

# Ports and adapters

> Up: [Architecture](README.md) · Related: [0002](../decisions/0002-agent-framework.md), [0003](../decisions/0003-llm-provider.md), [System](system.md)

`[CONFIRMED]` Feature code only talks to **ports** (our own interfaces). Vendor details live only in **adapters**. Changing a vendor means writing a new adapter, not changing features.

The interfaces are in `apps/api/app/ports/`. Queue and Realtime work; the others are filled in by the feature that needs them first.

| Port | Job | First adapter | Decision |
|---|---|---|---|
| LLM | Model calls, token usage | OpenAI, Gemini, DeepInfra; chosen per business in the DB | `[CONFIRMED]` ([0003](../decisions/0003-llm-provider.md)) |
| AgentRuntime | Runs an agent with its instructions and tools | Agno | `[CONFIRMED]` ([0002](../decisions/0002-agent-framework.md)) |
| SpeechToText | Text of a voice note | None yet: the AI doesn't answer voice notes | `[CONFIRMED]` ([AI agents](../product/features/ai-agents.md)) |
| Channel | Send and receive on WhatsApp, Instagram and Messenger | Meta APIs | `[PROPOSED]` |
| Queue | Background and scheduled jobs | Postgres-based | `[CONFIRMED]` |
| Realtime | Live inbox updates | SSE to the browser | `[CONFIRMED]` |
| Storage | Files and media | Local disk | `[PROPOSED]` |
| Tools | What agents can call | Built-in tools; connectors and MCP later | `[PROPOSED]` |
