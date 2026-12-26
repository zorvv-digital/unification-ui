---
title: Playground
decision: confirmed
dev: in-progress
updated: 2026-12-26
---

# Playground

> Up: [Features](README.md) · Related: [AI agents](ai-agents.md), [Playbook](playbook.md)

- `[CONFIRMED]` The business chats with a **builder agent**. It analyses what they say and changes the sales agent's prompt and instructions.
- `[CONFIRMED]` Changes are saved to the database as JSON/JSONB, and the sales agent runs from that.
- `[CONFIRMED]` The business tests how the agent behaves here.
- `[CONFIRMED]` Builder agent is built with **Agno** (same framework as the sales agent).
- `[CONFIRMED]` Flow: the business **chats with its agent** normally. When a reply isn't liked, they tell the builder what was wrong and how it should be ("not like this, like this, because…"). The builder takes that feedback + the **current prompt from the DB**, modifies the prompt, and **saves it back to the DB**. The next agent run loads the prompt from the DB, so behaviour changes.
- `[CONFIRMED]` The prompt is split into **sections**; the builder edits sections, and **locked rules** can't be changed.
- `[CONFIRMED]` Builder output always uses **structured outputs** with a JSON schema ([0011](../../decisions/0011-llm-structured-outputs.md)).
- `[CONFIRMED]` UI: a **chat interface** to talk with the current agent. Each AI reply has a **Report** button; the owner writes what they didn't like. The chat context + the reported reply + the feedback go to the builder, which rebuilds the agent prompt.
- `[CONFIRMED]` **No Publish step for now**: the builder's change applies to the agent directly.
- `[CONFIRMED]` **Prompt versions**: the owner can **"Save this version"** (marked) and **revert** to a saved version easily.
- `[CONFIRMED]` Unmarked versions are **deleted after 30 days**; the UI tells the owner this.
