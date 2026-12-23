# Proposal: unified-inbox

> Docs: [Unified inbox](../../../docs/product/features/unified-inbox.md) · [Quick replies](../../../docs/product/features/quick-replies.md) · [Roles: chat ownership](../../../docs/product/roles.md#chat-ownership-avoids-conflicts) · [AI controls](../../../docs/product/features/ai-controls.md) · [Handover](../../../docs/product/features/handover.md) · [Meta compliance](../../../docs/integrations/meta/compliance.md) · [Meta research](../../../docs/research/meta-platform.md#broadcast-rules-by-channel)

## Why

Core screen: WhatsApp, Instagram and Messenger chats in one place, so the team follows up fast and no customer is forgotten.

## What Changes

- Incoming messages and media become chats; the team replies by hand; ticks and retry.
- Filters and search; "Waiting 12 min" badge with mark done.
- Quote a message, team-only notes, "Mark as converted", unsent text kept per chat.
- Claim, assign, release a chat.
- Reply window per channel: 24 hours; a person up to 7 days on Instagram/Messenger; WhatsApp template after 24 hours.
- Quick replies.
- Shows AI state in the chat: switch, reason, warning triangle, "Reply with AI", handover marker, Resolve.

**Out:** connecting channels, webhook receipt, tokens (`meta-channel-connection`). AI rules, drafting, handover logic (`ai-agent-runtime`). Contact fields (`contacts`). Tag logic (`tagging`). Template creation (`campaigns`). Alerts (`platform-ops`). Hiding chats per salesperson (too complex; only R1 applies).

## Capabilities

### New Capabilities
- `inbox/conversations`, `inbox/messages`, `inbox/reply-window`, `inbox/assignment`, `inbox/quick-replies`, `inbox/ai-in-chat`

### Modified Capabilities
- None.

## Impact

- Tables: `conversations`, `messages`, `attachments`, `conversation_reads`, `quick_replies`. Port: `Storage`.
- Depends on `identity-and-access`, `contacts`, `meta-channel-connection`. Used by AI, tagging, campaigns, overview.
