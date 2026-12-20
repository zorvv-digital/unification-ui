---
title: Connectors
decision: confirmed
dev: not-started
updated: 2026-12-17
---

# Connectors

> Up: [Features](README.md) · Related: [AI agents](ai-agents.md), [Playbook](playbook.md), [Integrations](../../integrations/README.md)

A connector is something the AI agent can use when it decides it needs it.

| Connector | What it gives the agent | When |
|---|---|---|
| **Products catalog** (built-in) | Search products and prices | v1 |
| **Files library** (built-in) | Send PDFs and brochures | v1 |
| **Instructions** (built-in, text only) | A named piece of text, such as an FAQ or "what to do in scenario X" | v1 |
| Shopify, Gmail, MCP | External data and actions | After v1 |

## Instructions connector

- `[CONFIRMED]` Plain text, used **instead of RAG**. It works like a skill or a tool: the agent always sees the **name and description**, and reads the full text **only when it decides it's relevant**.
- `[CONFIRMED]` Example: an "FAQ" instruction holding answers to common questions. The agent reads it when a customer asks something it covers, then replies.
