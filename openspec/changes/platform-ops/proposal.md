# Proposal: platform-ops

> Docs: [Notifications](../../../docs/product/features/notifications.md) · [Meta compliance](../../../docs/integrations/meta/compliance.md) · [Modules](../../../docs/architecture/modules.md) · [Spec plan](../../../docs/plan/spec-plan.md)

## Why

`[CONFIRMED]` Salespeople get PWA push (handover, assignment). Meta requires a data deletion callback. Audit log + monitoring keep the platform safe and debuggable.

## What Changes

- Audit log: record sensitive actions; admin views list.
- PWA Web Push: subscribe, send on events, in-app notification list.
- Meta data deletion callback + status page.
- Monitoring: error tracking, structured logs, uptime check on `/health`.

**Out:** email/SMS notifications, platform admin panel (spec 14), business self-delete flow, analytics.

## Capabilities

### New Capabilities
- `platform/audit-log`
- `platform/push-notifications`
- `platform/data-deletion`
- `platform/monitoring`

### Modified Capabilities
- None.

## Impact

- Tables: `audit_log`, `push_subscriptions`, `notifications`, `notification_preferences`, `deletion_requests`.
- Services used by other modules: `audit.record(...)`, `notify(...)`.
- Deps `[PROPOSED]`: `pywebpush` (api), Sentry SDK (api + web), service worker in web.
- Depends on: setup-foundation (jobs, SSE), identity-and-access.
