# Proposal: plans-and-usage

> Docs: [0004](../../../docs/decisions/0004-pricing-model.md) · [Scope](../../../docs/product/scope.md) · [Data model](../../../docs/architecture/data-model.md) · [Spec plan](../../../docs/plan/spec-plan.md)

## Why

`[CONFIRMED]` Yearly pricing unlocks features; code checks allowances, never plan names; plans are data; every billable action recorded from day one; billing parked.

## What Changes

- Plans + entitlements as data (seeded).
- Each business has one subscription (plan, start, end). Assigned at signup `[PROPOSED]` and by platform admin (change 14).
- `Entitlements` service: `check(workspace, key, amount)`; `record_usage(...)`.
- Usage events table (append-only, idempotent).
- Owner page: plan, limits, usage this period.
- Behaviour on limit reached and on plan expiry `[PROPOSED]`.

**Out:** payments, invoices, self-serve upgrade (billing parked). Plan editing UI (change 14 changes a business's plan only).

## Capabilities

### New Capabilities
- `billing/entitlements`: plans, subscriptions, allowance checks, expiry.
- `billing/usage`: usage recording + period totals.

### Modified Capabilities
- None.

## Impact

- Tables: `plans`, `plan_entitlements`, `subscriptions`, `usage_events`.
- Module: `apps/api/app/modules/billing`.
- Used by: identity (seats), channels (3), agents (6), campaigns (10), contacts (5), files (7).
- Depends on `identity-and-access`.
