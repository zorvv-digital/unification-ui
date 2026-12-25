# Proposal: platform-admin

> Docs: [Platform admin](../../../docs/product/features/platform-admin.md) · [Plans](../../../docs/product/features/plans.md)

## Why

We (Verde/Zorvv) must see all businesses, raise limits, and stop a business when needed.

## What Changes

- Businesses table: name, owner, members, AI replies this month, channels, status; search.
- Change limits for one business.
- Block / unblock.

**Out:** reading customer chats, payments, plan editing, logging in as a business, deleting a business.

## Capabilities

### New Capabilities
- `platform/admin-panel`

### Modified Capabilities
- None.

## Impact

- Columns: `users.is_platform_admin`, `workspaces.status`, `blocked_at`, `blocked_by`.
- Depends on `identity-and-access`, `plans-and-usage`, `meta-channel-connection`.
