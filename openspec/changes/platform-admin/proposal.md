# Proposal: platform-admin

> Docs: [Platform admin](../../../docs/product/features/platform-admin.md) · [0004](../../../docs/decisions/0004-pricing-model.md) · [Spec plan](../../../docs/plan/spec-plan.md)

`[PROPOSED]` This being its own change (spec 14). Feature itself `[CONFIRMED]`.

## Why

`[CONFIRMED]` Basic admin panel for us (Verde/Zorv): see all businesses, see and change their plan, block or unblock a business. Billing parked → plans set manually here.

## What Changes

- Platform admins = flag on `users`, set by CLI script.
- `/admin`: business list (search, filter), business detail, change plan + end date, block/unblock with reason.
- Blocked business: members see "suspended" screen; API refuses business endpoints; AI + campaigns + sends paused.

**Out:** editing plan definitions (seed/migration), impersonation, refunds/invoices, user-level ban, analytics.

## Capabilities

### New Capabilities
- `platform/admin-panel`: admin access, list, detail, plan change, block/unblock.

### Modified Capabilities
- None.

## Impact

- Columns: `users.is_platform_admin`; `workspaces.status`, `blocked_at`, `blocked_reason`.
- Uses `subscriptions` (change 11), `audit_log` (change 13).
- Depends on `identity-and-access`, `plans-and-usage`.
