---
title: Connectors
decision: confirmed
dev: in-progress
updated: 2026-12-24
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
- `[CONFIRMED]` **Knowledge** menu with tabs: Products · Files · Instructions · Offers.
- `[CONFIRMED]` Product fields: name, price (AED), description, category, image, on/off.
- `[CONFIRMED]` Product CSV import: **in v1**, alongside adding products one by one. Why: businesses with hundreds of products cannot add them by hand. (Contacts still have no CSV import.)
- `[CONFIRMED]` File size: PDF up to 25 MB, images (JPG/PNG) up to 5 MB. Why: WhatsApp rejects images over 5 MB; smaller PDFs open quickly on a phone.
- `[CONFIRMED]` File name: defaults to the uploaded file's own name. **Rename inline with one click**: click the name, it becomes an editable selected field, type the new name (like renaming a chat in Claude Code). No separate dialog. Why: renaming must be effortless.
- `[CONFIRMED]` Editing Knowledge: admin always; a salesperson only with the **"Edit knowledge"** permission, **off by default**. Why: a wrong price here reaches customers directly.
- `[CONFIRMED]` The AI sends a file itself when the customer asks for it or it is relevant (e.g. the price list). **Only files the business uploaded.** Why: saves the sales team work, and the AI can never send anything else.
- `[CONFIRMED]` Limits per business: 5,000 products, 200 files, 50 instructions; can be raised later. Why: stops misuse and keeps the AI fast.
