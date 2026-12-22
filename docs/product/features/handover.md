---
title: AI to human handover
decision: confirmed
dev: not-started
updated: 2026-12-23
---

# AI to human handover

> Up: [Features](README.md) · Related: [AI on/off controls](ai-controls.md), [Playbook](playbook.md)

- `[CONFIRMED]` The **AI decides** when to hand over, for example once the conversation reaches a certain conversion stage. The prompt and instructions set that limit.
- `[CONFIRMED]` Handed-over chats get a **separate marker** with the reason, visible in the inbox list without opening the chat.
- `[CONFIRMED]` A handover does **not** switch the AI off. Instead, the fact that the chat was handed over is **injected into the agent's context** on every later turn. The agent then decides from the chat history:
  - small talk or follow-ups (for example, the customer just says "hi"): the agent may reply;
  - business decisions: the agent doesn't answer them. It tells the customer a human will get back to them.
- `[CONFIRMED]` The AI on/off switches ([ai-controls](ai-controls.md)) still turn the AI off completely when someone wants that.
- `[CONFIRMED]` Handover has a **reason type (enum)** plus a **message** explaining why. The agent must give both when it calls the handover tool. Examples: converted / ready to buy, customer asked for a person, …
- `[CONFIRMED]` The chat shows "This chat is handed over" with a **Resolve** button; Resolve turns it back into a normal chat.
- `[CONFIRMED]` While handed over, the AI still answers what it safely can (e.g. "hi" two days later, "are you open now?"). For anything that needs the human, it says something like "Our team will reply soon, please wait". The handover stays on so the sales team sees it.
- `[CONFIRMED]` The **reason list must be designed carefully by the developer of this feature**: walk through each real sales scenario and decide when a handover is needed. It isn't a quick PM decision. Starting point (not final): ready to buy · asked for a person · complaint · needs approval · can't find the answer · after-sale question · can't read the message · sensitive/abusive · other (always with a message).
