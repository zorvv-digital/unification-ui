---
title: Unified inbox
decision: confirmed
dev: not-started
updated: 2026-12-23
---

# Unified inbox

> Up: [Features](README.md) · Related: [Meta integration](../../integrations/meta/README.md), [Tagging](tagging.md)

- `[CONFIRMED]` WhatsApp, Instagram and Facebook Messenger conversations in one inbox.
- `[CONFIRMED]` The chat experience matches each platform's own.
- `[CONFIRMED]` Contacts are grouped by the platform they came from.
- `[CONFIRMED]` The sales team sees the chats and follows up manually. A chat can be assigned to one person ([chat ownership](../roles.md#chat-ownership-avoids-conflicts)).
- `[CONFIRMED]` No linking of the same person across channels ([0007](../../decisions/0007-contact-identity.md)).
- `[CONFIRMED]` Filters: channel, assigned person, unread, waiting for our reply, AI handed over, AI on/off, tags, WhatsApp 24-hour window closed, date, search.
- `[CONFIRMED]` **"Waiting 12 min" badge**: how long the customer has waited without our reply, so sales can focus. The team can **mark it done**, which hides the badge.
- `[CONFIRMED]` Message ticks (sent, delivered, read) + retry on failure.
- `[CONFIRMED]` Reply to a specific message (quote), as in WhatsApp.
- `[CONFIRMED]` Team-only notes inside a chat.
- `[CONFIRMED]` "Mark as converted" button.
- `[CONFIRMED]` After "mark done", a new customer message **restarts** the waiting badge.
- `[CONFIRMED]` Unsent text stays as a **draft** per chat when switching chats.
