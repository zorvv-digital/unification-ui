---
title: How a business connects
decision: confirmed
dev: not-started
updated: 2026-12-24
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
- (2026-12-24) Data deletion: a public page tells customers to email us; we delete by hand. Why: Meta accepts it, simplest.
- Data comes in by Meta webhooks; sending uses Meta's send APIs (WhatsApp Cloud API, Instagram/Messenger Send API).

Spec: [meta-channel-connection](../../../openspec/changes/meta-channel-connection/design.md).

## Channels page `[CONFIRMED]` (PM, 2026-12-24)

`Settings › Channels`: one row per connected account; each channel can be connected from here.

- **Connected** (Disconnect button): shown only after we check that messages really reach us. Why: other developers reported connections that looked fine but received nothing.
- **Connection lost** (Reconnect button): "New messages are not coming in." The admin gets an alert.
- **Not connected** (Connect button).
- WhatsApp with the phone app: reminder to open the phone app at least every 13 days. Why: Meta ends the connection after about 14 days without use.

## Flows `[CONFIRMED]` (Meta's way)

From the [research](../../research/meta-platform.md).

| Channel | Flow |
|---|---|
| WhatsApp | Embedded Signup v5 popup → our backend exchanges the code for a business token → subscribes to webhooks → registers the number. |
| WhatsApp (Coexistence) | Same flow, but the business keeps its WhatsApp Business app and can import 6 months of history once. |
| Instagram | Business Login for Instagram (no Facebook Page needed). |
| Messenger | Facebook Login for Business → the business picks a Page → we store the Page token and subscribe to webhooks. |
