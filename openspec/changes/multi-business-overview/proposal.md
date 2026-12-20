# Proposal: multi-business-overview

> Docs: [Multi-business](../../../docs/product/features/multi-business.md) · [Reports](../../../docs/product/features/reports.md) · [Roles](../../../docs/product/roles.md) · [Spec plan](../../../docs/plan/spec-plan.md)

## Why

`[CONFIRMED]` User sees all businesses under them. Step 2 of multi-business (step 1 = switcher, in identity-and-access). `[CONFIRMED]` v1 basic reports: leads, conversions, AI replies, handovers.

## What Changes

- `/overview`: one card per business the user belongs to (unread chats, waiting after handover, new leads today).
- `/reports`: basic counts for the current business, date range.
- Read-only. No new tables. Counts come from other modules' `service.py`.

**Out:** detailed analytics, charts beyond counts, exports, cross-business report totals, switcher (identity-and-access).

## Capabilities

### New Capabilities
- `insights/overview`: per-business cards across memberships.
- `insights/reports`: basic counts per business.

### Modified Capabilities
- None.

## Impact

- API: `GET /api/v1/overview`, `GET /api/v1/workspaces/{id}/reports`.
- Web: `/overview`, `/reports`.
- Depends on: identity-and-access, unified-inbox, contacts, ai-agent-runtime (count functions).
