# Proposal: plans-and-usage

> Docs: [Plans](../../../docs/product/features/plans.md) · [0004](../../../docs/decisions/0004-pricing-model.md) · [Platform admin](../../../docs/product/features/platform-admin.md)

## Why

Limits stop misuse now; recorded usage lets us set prices later.

## What Changes

- One standard plan, stored as data, given to every business.
- Limits: 20 members, 5,000 products, 200 files, 50 instructions, 50 tags, 10 custom contact fields. AI use: no limit.
- Per-business limit changes without a code change.
- AI use recorded from day one.

**Out:** payments, trial, plan end date, Plans page for businesses, AI credits (v2).

## Capabilities

### New Capabilities
- `billing/limits`, `billing/usage`

### Modified Capabilities
- None.

## Impact

- Tables: `plans`, `workspace_limits`, `usage_events`; column `workspaces.plan_id`.
- Used by `identity-and-access`, `contacts`, `tagging`, `agent-connectors`, `ai-agent-runtime`, `platform-admin`.
