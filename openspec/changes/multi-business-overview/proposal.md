# Proposal: multi-business-overview

> Docs: [Reports](../../../docs/product/features/reports.md) · [Multi-business](../../../docs/product/features/multi-business.md) · [Roles](../../../docs/product/roles.md)

The folder name is historical: the page with cards for all businesses was dropped (2026-12-24). This change is the **Overview dashboard of one business**.

## Why

The admin sees at a glance how the business is doing and which chats need someone now.

## What Changes

- Overview page: new leads, converted, AI replies, handovers for Today / 7 days / 30 days.
- "Needs attention now": unread chats and chats waiting for a person, each opens the filtered inbox.
- Owner always; salespeople only with "View dashboard" (R10, off by default).

**Out:** charts, analytics, export, numbers per salesperson, cards across businesses.

## Capabilities

### New Capabilities
- `insights/overview`

### Modified Capabilities
- None.

## Impact

- No tables. Depends on `identity-and-access`, `contacts`, `unified-inbox`, `ai-agent-runtime`.
