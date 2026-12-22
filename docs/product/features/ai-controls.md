---
title: AI on/off controls
decision: confirmed
dev: not-started
updated: 2026-12-23
---

# AI on/off controls

> Up: [Features](README.md) · Related: [Handover](handover.md), [Roles: chat ownership](../roles.md#chat-ownership-avoids-conflicts)

`[CONFIRMED]` AI auto-reply can be switched off at three levels:

| Level | Effect | Who can switch it |
|---|---|---|
| Whole account | No AI replies anywhere | Admin |
| Platform | No AI replies in any chat on that platform | Admin |
| One chat | No AI replies in that chat only | The assigned person or the admin ([why](../roles.md#chat-ownership-avoids-conflicts)) |

## Active hours

- `[CONFIRMED]` v1: the business sets **time windows** when the AI is active. **Outside the windows, the AI doesn't reply.**
- `[CONFIRMED]` Either way round works: for example, humans handle chats during business hours and the AI handles them at night, or the reverse.
- `[CONFIRMED]` Controls live in **Settings → AI controls** and in the **chat header** (for the owner/assignee).
- `[CONFIRMED]` The on/off rules across all levels must be written precisely, with every conflict resolved. Analysis: [ai-switch-rules](../../research/ai-switch-rules.md) (in progress).
- `[CONFIRMED]` **Reply delay**: a configurable **random range** in Settings (e.g. 5–10 s; can be 0). Why: a natural, human feel.
- `[CONFIRMED]` **Human-first timer**: configurable (e.g. 1 min). The AI replies only if no human replied within that time. Why: gives the sales team the first chance; the AI covers when they're busy.
- `[CONFIRMED]` UI and API page map for AI controls: approved.
- `[CONFIRMED]` **Keep it simple**: no locks, no complex override features.
- `[CONFIRMED]` New business: AI switch **OFF** by default.
- `[CONFIRMED]` Turning the AI on: it replies only to **new** messages, never to old ones.
- `[CONFIRMED]` **"Reply with AI" button** in the chat: the AI reads the recent chat and drafts a reply into the composer; the person reviews and **sends it manually** (never auto-sent).
- `[CONFIRMED]` Active hours: no extra time when they end. Outside active hours the AI sends an **away message** (e.g. "I'm the AI assistant; my active hours have ended; I can reply at 9:00"). Whether it says "AI" is a **business setting**.
- `[CONFIRMED]` A human can reply **any time**. When a team member is typing or has just replied, the AI **waits 10 minutes** before replying (it isn't switched off).
- `[CONFIRMED]` Whenever the AI doesn't reply, the chat shows the **reason** to the team (e.g. "AI didn't reply: a salesperson was replying"), so it never looks like the system is broken.
- `[CONFIRMED]` Chat switch while a higher switch is off: show a **warning triangle icon** next to it; hovering explains why (e.g. "AI is off for the whole business in Settings").
- `[CONFIRMED]` Every delay, timer, wait and retry (reply delay, human-first timer, 10-minute wait, retries) runs through the **job queue**, never in-process sleeps. Why: survives restarts and respects LLM and Meta rate limits.
- `[CONFIRMED]` No special claim rule (keep it simple). A removed member's chats just become unassigned. Admin can switch the AI in an unassigned chat without claiming it.
- `[CONFIRMED]` The away message is sent **once** per customer, then the AI stays quiet until active hours start again. Why: no repeated identical messages.
