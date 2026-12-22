---
title: How a business connects
decision: confirmed
dev: not-started
updated: 2026-12-21
---

# How a business connects

> Up: [Meta integration](README.md) · Related: [Research: Meta platform](../../research/meta-platform.md), [Setup](setup.md)

## Product rules `[CONFIRMED]` (PM, 2026-12-21)

Where Meta defines how something works, we follow Meta's standard/recommended way. Recheck Meta details against Meta's docs at build time.

- WhatsApp: Meta Embedded Signup popup.
- Coexistence required: the business uses its WhatsApp Business phone app and our app together; old chats (6 months) + contacts come in once after connect.
- Instagram: Business Login for Instagram, as Meta recommends. Messenger: Facebook Login → pick Page, as Meta recommends.
- Any number of WhatsApp numbers / Instagram accounts / Pages per business; no cap.
- An account connected to one business can never be connected to another → blocked.
- Disconnect: old chats stay visible, read-only; reconnecting reuses the same channel.
- Data comes in by Meta webhooks; sending uses Meta's send APIs (WhatsApp Cloud API, Instagram/Messenger Send API).

Spec: [meta-channel-connection](../../../openspec/changes/meta-channel-connection/design.md).

## Flows `[CONFIRMED]` (Meta's way)

From the [research](../../research/meta-platform.md).

| Channel | Flow |
|---|---|
| WhatsApp | Embedded Signup v4 popup → our backend exchanges the code for a business token → subscribes to webhooks → registers the number. |
| WhatsApp (Coexistence) | Same flow, but the business keeps its WhatsApp Business app and can import 6 months of history once. |
| Instagram | Business Login for Instagram (no Facebook Page needed). |
| Messenger | Facebook Login for Business → the business picks a Page → we store the Page token and subscribe to webhooks. |
