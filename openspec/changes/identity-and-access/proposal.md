# Proposal: identity-and-access

> Docs: [0008](../../../docs/decisions/0008-auth-and-database.md) · [0009](../../../docs/decisions/0009-login-and-local-development.md) · [Signup](../../../docs/product/features/signup.md) · [Login](../../../docs/product/features/login.md) · [Roles](../../../docs/product/roles.md) · [0005](../../../docs/decisions/0005-roles-and-permissions.md) · [Multi-business](../../../docs/product/features/multi-business.md) · [Spec plan](../../../docs/plan/spec-plan.md)

## Why

Every feature needs a user in a business with known permissions. Self signup = entry point. Admin creates sales accounts and toggles R1–R9.

## What Changes

- `/signup`, `/signup/business`: Google or email+password (Supabase), then create business.
- `/login`, `/forgot-password`, `/reset-password`, `/auth/callback`.
- `GET /api/v1/me` → user + businesses + permissions; open last-used business (`memberships.last_used_at`); top-bar switcher.
- Stay logged in until logout.
- Team page `[PROPOSED]`: admin invites salesperson by email, sets R1–R9, removes member.
- Permissions: roles = permission lists; per-member R1–R9; `require_permission()` used by every other change.
- `AuthProvider` port (Supabase JWT).

**Out:** Meta connect (change 3). Onboarding content. Overview cards (change 12). Seat limits (change 11). Platform admin (change 14).

## Capabilities

### New Capabilities
- `identity/signup`: Google or email+password; same email = same account.
- `identity/workspaces`: create business, caller = owner; isolation.
- `identity/login`: login, me, last-used business, switcher, password reset, logout.
- `identity/team`: invite, accept, list, remove members.
- `identity/permissions`: roles, R1–R9, permission checks.

### Modified Capabilities
- None.

## Impact

- Tables: `users`, `workspaces`, `memberships`, `roles`, `invites`.
- Ports: `AuthProvider` (verify token), `AuthAdmin` (send invite email) `[PROPOSED]`.
- Deps `[PROPOSED]`: `@supabase/supabase-js`, `@supabase/ssr` (web); `PyJWT` + JWKS, `httpx` for Supabase admin API (api).
- Depends on `setup-foundation`. Used by every later change.
