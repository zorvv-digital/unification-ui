---
title: Notifications
decision: confirmed
dev: not-started
updated: 2026-12-24
---

# Notifications

> Up: [Features](README.md) · Related: [Handover](handover.md), [Roles](../roles.md#chat-ownership-avoids-conflicts)

- `[CONFIRMED]` Salespeople get **PWA push notifications**, for example when the AI hands a chat over or a chat is assigned to them.
- `[CONFIRMED]` **Four alerts** (2026-12-24); tapping one opens the related chat or page:
  1. AI hands over a chat (shows the reason) → the assigned person; if nobody is assigned, everyone who can reply.
  2. A chat is assigned to you → you.
  3. A customer replies in your chat while the AI is off → you.
  4. A channel gets disconnected → admins.
- `[CONFIRMED]` No alert for messages the AI is handling. Why: too many alerts and people start ignoring them.
- `[CONFIRMED]` **Turning alerts on**: asked once after the first login ("Get alerts on this device?" → Not now / Turn on). Later changed in My settings › Notifications: one switch for all four alerts, per device, plus "Send test alert". Why ask: browsers only show alerts after the person allows them.
- `[CONFIRMED]` **iPhone**: show a short guide to add the app to the Home Screen first. Why: Apple allows web app alerts only then.
- Cost: standard Web Push sent from our own backend with our own keys; the browsers' push services don't charge.
