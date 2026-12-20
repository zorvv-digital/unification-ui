# Proposal: unified-inbox

> Docs: [Unified inbox](../../../docs/product/features/unified-inbox.md) · [Quick replies](../../../docs/product/features/quick-replies.md) · [Handover](../../../docs/product/features/handover.md) · [AI controls](../../../docs/product/features/ai-controls.md) · [Roles](../../../docs/product/roles.md) · [Meta compliance](../../../docs/integrations/meta/compliance.md) · [Spec plan](../../../docs/plan/spec-plan.md)

## Why

Core screen. WhatsApp, Instagram and Messenger chats in one place; sales team follows up manually; handover marker visible without opening a chat.

## What Changes

- Inbound pipeline: stored webhook event → conversation + message (+ media download).
- Outbound manual reply via Meta REST API; delivery statuses from webhooks.
- 24-hour window enforced per channel.
- Assign / claim / unassign (one person per chat).
- Chat-level AI switch (assigned person or admin; unassigned → claim first).
- List filters: channel, assigned, unassigned, handed over, unread, search.
- Handover marker + reason in the list.
- SSE live updates (new message, status, assignment, handover).
- Per-platform chat UI (WhatsApp / Instagram / Messenger look).
- Quick replies (saved answers, insert with a click).
- R1, R2, R3, R4 permission effects.

**Out:** connecting channels, webhook receipt, tokens (`meta-channel-connection`). Contact fields/import (`contacts`). AI reply pipeline, handover decision, account/platform AI switches, active hours (`ai-agent-runtime`). Tags (`tagging`). Templates/broadcasts (`campaigns`). Push notifications (`platform-ops`).

## Capabilities

### New Capabilities
- `inbox/conversations`: list, filters, detail, read state, handover marker.
- `inbox/messages`: inbound, outbound, media, statuses, 24h window.
- `inbox/assignment`: assign, claim, unassign, chat AI switch.
- `inbox/quick-replies`: CRUD + insert.
- `inbox/live-updates`: inbox SSE events.

### Modified Capabilities
- None.

## Impact

- Tables: `conversations`, `messages`, `attachments`, `quick_replies`, `conversation_reads`.
- Jobs: `process_inbound_event`, `download_media`, `send_message`.
- Storage port for media `[PROPOSED]`.
- Depends on `setup-foundation`, `identity-and-access`, `meta-channel-connection`, `contacts`.
- Owner: TBD.
