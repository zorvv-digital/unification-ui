# Proposal: platform-ops

> Docs: [Notifications](../../../docs/product/features/notifications.md) · [Handover](../../../docs/product/features/handover.md) · [UX messages](../../../docs/product/ux-messages.md)

## Why

A customer who needs a person must reach one fast, even when the app is closed.

## What Changes

- Four alerts on the phone or computer; tapping one opens the chat or page.
- Asked once after the first login; one switch per device; test alert.
- iPhone guide: add the app to the Home Screen first.

**Out:** email or SMS alerts, a switch per alert type, an alert list inside the app. **Not discussed yet, so not specced:** audit log, monitoring, Meta data deletion callback.

## Capabilities

### New Capabilities
- `platform/notifications`

### Modified Capabilities
- None.

## Impact

- Table: `push_subscriptions`. Port: `PushSender`. Dep `[PROPOSED]`: `pywebpush`.
- Depends on `setup-foundation`, `identity-and-access`. Called by `unified-inbox`, `ai-agent-runtime`, `meta-channel-connection`.
