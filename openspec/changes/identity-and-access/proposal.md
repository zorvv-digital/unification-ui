# Proposal: identity-and-access

> Docs: [Signup](../../../docs/product/features/signup.md) · [Login](../../../docs/product/features/login.md) · [Team](../../../docs/product/features/team.md) · [Roles](../../../docs/product/roles.md) · [Multi-business](../../../docs/product/features/multi-business.md) · [0008](../../../docs/decisions/0008-auth-and-database.md) · [0009](../../../docs/decisions/0009-login-and-local-development.md) · [0010](../../../docs/decisions/0010-email-provider.md)

## Why

Every feature needs a person, in a business, with known permissions.

## What Changes

- Signup (Google or email + password) creates a business; login, password reset, logout on this device.
- Last-used business opens; switcher in the top bar.
- Team page: invite by email, resend, cancel, permissions, remove, restore.
- Business settings: name + timezone.
- `require_permission()` used by every other change.

**Out:** several owners, permanent member delete, a page with cards for all businesses (dropped 2026-12-24), connecting channels, onboarding page content.

## Capabilities

### New Capabilities
- `identity/signup`, `identity/login`, `identity/workspaces`, `identity/team`, `identity/permissions`

### Modified Capabilities
- None.

## Impact

- Tables: `users`, `workspaces`, `memberships`, `invites`. Ports: `AuthProvider`, `EmailSender` (Brevo).
- Depends on `setup-foundation`. Used by every later change.
