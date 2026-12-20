---
title: "0007: No contact linking across channels"
decision: confirmed
updated: 2026-12-17
---

# 0007: No contact linking across channels

> Up: [Decisions](README.md) · Related: [Unified inbox](../product/features/unified-inbox.md), [Research: Meta user IDs](../research/meta-platform.md#whatsapp-user-ids-bsuid)

- `[CONFIRMED]` We **don't** link or merge the same person across WhatsApp, Instagram and Messenger. It adds complexity we don't need. Each channel conversation has its own contact.
- `[CONFIRMED]` The phone number is not used as a key, because WhatsApp can send a user ID without a phone number ([data model](../architecture/data-model.md)).
