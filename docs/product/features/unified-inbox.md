---
title: Unified inbox
decision: confirmed
dev: in-progress
updated: 2026-12-24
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
- `[CONFIRMED]` **Reply after 24 hours** (2026-12-24): on Instagram and Messenger, a **person** can type a reply until 7 days after the customer's last message, sent with Meta's Human Agent tag; the AI can't reply in that time. The chat says so and shows the days left. After 7 days: wait for the customer to message. WhatsApp after 24 hours: approved template only. Why: a late reply doesn't lose the customer, and Meta says these replies must be sent manually ([rules](../../research/meta-platform.md#broadcast-rules-by-channel)).
- `[CONFIRMED]` Needs Meta App Review for Human Agent + business verification.
- `[OPEN]` Is the "Reply with AI" draft button also off between 24 hours and 7 days? Meta's pages don't say whether an AI draft sent by a person counts as manual.
