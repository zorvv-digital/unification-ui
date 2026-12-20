# Tasks: identity-and-access

Owner **TBD** (assigned later). Format: `owner · hours · depends · tests first`.

## 1. Supabase

- [ ] 1.1 Shared dev project; Google provider; min password 8; redirect URLs; D4; D9; invite + reset email templates. Env names in READMEs. — TBD · 2h · setup-foundation 2.1 · manual dashboard test signup
- [ ] 1.2 `DATABASE_URL` → Supabase dev; tests stay on local Docker Postgres. Verify `alembic upgrade head` on both. — TBD · 1h · 1.1 · existing DB fixture test

## 2. Database

- [ ] 2.1 Migration: `users`, `workspaces`, `roles` (+ seed owner/sales), `memberships`, `invites`. Verify up/down. — TBD · 3h · setup-foundation 2.1 · migration test (tables, uniques, seed)

## 3. Auth

- [ ] 3.1 `AuthProvider` + `AuthAdmin` ports; fake + Supabase adapters (JWKS cache; exp/iss/aud). — TBD · 3h · setup-foundation 1.2 · valid/expired/forged tests (local JWKS fixture)
- [ ] 3.2 `get_current_user` + lazy upsert. Scenarios: No token, Bad token, First request. — TBD · 2h · 2.1, 3.1 · 3 scenario tests

## 4. Businesses

- [ ] 4.1 `POST /api/v1/workspaces`. Scenarios: Created, Bad name, No login. — TBD · 3h · 3.2 · 3 tests
- [ ] 4.2 Double-submit guard + 429. — TBD · 2h · 4.1 · 2 tests
- [ ] 4.3 `get_membership` (404) + test-only endpoint. Scenario: Other business. — TBD · 2h · 4.1 · isolation test

## 5. Me + switcher (API)

- [ ] 5.1 `GET /api/v1/me` (sorted, active only, permissions). Scenarios: Member of two, Only own memberships, No token. — TBD · 3h · 4.3, 6.1 · 3 tests
- [ ] 5.2 `PUT /api/v1/me/current-workspace`. Scenarios: Switch, Switch to non-member. — TBD · 1h · 5.1 · 2 tests

## 6. Permissions

- [ ] 6.1 `effective_permissions`, `require_permission`, keys constant. Scenarios: Seeded roles, Defaults, Owner unaffected, Denied, Different rules per business. — TBD · 3h · 4.3 · 5 tests

## 7. Team (API)

- [ ] 7.1 `GET members`, `POST invites` (+ `AuthAdmin`), resend, revoke. Scenarios: Invite new email, Invite existing account, Already member, Salesperson tries to invite. — TBD · 4h · 6.1, 3.1 · 4 tests
- [ ] 7.2 `GET /invites/{token}`, `POST /invites/{token}/accept`. Scenarios: Accept with password, Expired invite, email mismatch. — TBD · 3h · 7.1 · 3 tests
- [ ] 7.3 `PATCH`/`DELETE members/{id}`. Scenarios: Admin toggles, Remove member, Cannot remove last owner, Other business member. Unassign hook stub for inbox. — TBD · 3h · 7.1 · 4 tests

## 8. Web client

- [ ] 8.1 `@supabase/ssr` clients, `/auth/callback` (landing + pending invite), Bearer in API client, regen types, `useMe()` + `can(permission)`. — TBD · 3h · setup-foundation 7.1, 5.1 · header + landing unit tests

## 9. Web pages

- [ ] 9.1 `/signup`. — TBD · 3h · 8.1 · 4 Vitest
- [ ] 9.2 `/signup/business`. — TBD · 2h · 8.1 · 3 Vitest
- [ ] 9.3 Verification banner + resend cooldown. — TBD · 2h · 8.1 · 2 Vitest
- [ ] 9.4 `/login`. — TBD · 2h · 8.1 · 3 Vitest (idle, error, submitting)
- [ ] 9.5 `/forgot-password`, `/reset-password`. — TBD · 3h · 8.1 · 4 Vitest
- [ ] 9.6 App shell top bar: switcher, user menu, logout; `/w/{id}` layout + placeholder inbox. — TBD · 3h · 8.1, 5.2 · 3 Vitest
- [ ] 9.7 `/w/{id}/settings/team`: list, invite dialog, member drawer, R1–R9 switches. — TBD · 4h · 7.3, 9.6 · 4 Vitest
- [ ] 9.8 `/invite/{token}` all states. — TBD · 3h · 7.2, 8.1 · 4 Vitest

## 10. E2E

- [ ] 10.1 Playwright: email signup → `/onboarding`; logout; login → same business. — TBD · 3h · 9.1, 9.4, 9.6 · e2e
- [ ] 10.2 Playwright: invite → accept with password → lands in business as sales; team page hidden for sales. — TBD · 3h · 9.7, 9.8 · e2e
- [ ] 10.3 Manual Google path: new → `/signup/business`; password user → same account; reset email flow. Result in PR. — TBD · 1h · 9.2, 9.5 · manual checklist

## 11. Docs

- [ ] 11.1 `signup.md`, `login.md` dev → `done`; update `data-model.md`, `ports.md`, `roles.md` (keys). Module README (deps for other changes). Link check passes. — TBD · 1h · all · none
