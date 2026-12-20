---
title: AI on/off controls
decision: confirmed
dev: not-started
updated: 2026-12-17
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
