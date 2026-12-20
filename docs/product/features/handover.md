---
title: AI to human handover
decision: confirmed
dev: not-started
updated: 2026-12-17
---

# AI to human handover

> Up: [Features](README.md) · Related: [AI on/off controls](ai-controls.md), [Playbook](playbook.md)

- `[CONFIRMED]` The **AI decides** when to hand over, for example once the conversation reaches a certain conversion stage. The prompt and instructions set that limit.
- `[CONFIRMED]` Handed-over chats get a **separate marker** with the reason, visible in the inbox list without opening the chat.
- `[CONFIRMED]` A handover does **not** switch the AI off. Instead, the fact that the chat was handed over is **injected into the agent's context** on every later turn. The agent then decides from the chat history:
  - small talk or follow-ups (for example, the customer just says "hi"): the agent may reply;
  - business decisions: the agent doesn't answer them. It tells the customer a human will get back to them.
- `[CONFIRMED]` The AI on/off switches ([ai-controls](ai-controls.md)) still turn the AI off completely when someone wants that.
