---
title: How a business connects
decision: proposed
dev: not-started
updated: 2026-12-17
---

# How a business connects

> Up: [Meta integration](README.md) · Related: [Research: Meta platform](../../research/meta-platform.md), [Setup](setup.md)

`[PROPOSED]` A summary from the [research](../../research/meta-platform.md). The detailed guide comes after the audit.

| Channel | Flow |
|---|---|
| WhatsApp | Embedded Signup v4 popup → our backend exchanges the code for a business token → subscribes to webhooks → registers the number. |
| WhatsApp (Coexistence) `[CONFIRMED]` v1 | Same flow, but the business keeps its WhatsApp Business app and can import 6 months of history once. |
| Instagram | Business Login for Instagram (no Facebook Page needed). |
| Messenger | Facebook Login for Business → the business picks a Page → we store the Page token and subscribe to webhooks. |
