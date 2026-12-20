# Design: identity-and-access

> Docs: [0008](../../../docs/decisions/0008-auth-and-database.md) · [0009](../../../docs/decisions/0009-login-and-local-development.md) · [Signup](../../../docs/product/features/signup.md) · [Login](../../../docs/product/features/login.md) · [Roles](../../../docs/product/roles.md) · [setup-foundation](../setup-foundation/design.md)

`[CONFIRMED]` = PM decided. `[PROPOSED]` = awaiting PM; all in Values to confirm.

## Decisions

- `[CONFIRMED]` Supabase Auth: Google + email/password; same email = same account.
- `[CONFIRMED]` Supabase Postgres as plain Postgres (SQLAlchemy + Alembic). No RLS, auto-APIs, browser→DB.
- `[CONFIRMED]` Browser → Supabase for auth; our API creates business.
- `[CONFIRMED]` `AuthProvider` port checks tokens.
- `[CONFIRMED]` Verification non-blocking; banner; Google = verified.
- `[CONFIRMED]` Password ≥8. Terms checkbox. Signup → `/onboarding`.
- `[CONFIRMED]` Login: last-used business + top-bar switcher; `memberships.last_used_at`; `GET /api/v1/me` → `{user, workspaces[]}`.
- `[CONFIRMED]` Reset: Supabase email → `/reset-password`. Logged in until logout.
- `[CONFIRMED]` Role = named permission list; admin creates sales accounts; R1–R9 table + defaults (roles.md).
- `[CONFIRMED]` Dev: shared cloud Supabase dev project. Tests: local Postgres in Docker, fake `AuthProvider`.
- `[PROPOSED]` D1: verify JWT locally via project JWKS (asymmetric), cache 10 min.
- `[PROPOSED]` D2: lazy `users` upsert on first API request; no trigger on `auth.users`.
- `[PROPOSED]` D3: same email = Supabase automatic identity linking.
- `[PROPOSED]` D4: "Confirm email" not required for login; verified from token `email_confirmed_at`.
- `[PROPOSED]` D5: web `@supabase/ssr`, session in cookies, `Authorization: Bearer <token>` to API.
- `[PROPOSED]` D6: business-scoped API paths `/api/v1/workspaces/{workspace_id}/...`; web routes `/w/{workspace_id}/...`. Convention for all changes.
- `[PROPOSED]` D7: invite = our `invites` row + Supabase admin `inviteUserByEmail` (new email) or magic link (existing account); accept page `/invite/{token}`.
- `[PROPOSED]` D8: R1–R9 stored as per-member overrides on `memberships.rules` jsonb; effective = role permissions ∪ enabled rules.
- `[PROPOSED]` D9: Supabase sessions: no time-box, no inactivity timeout; refresh token rotation on.
- `[PROPOSED]` D10: multiple owners allowed; owner can change a member's role (owner ↔ sales).

## Data model

Columns `[PROPOSED]`:
```
users        id uuid PK (=Supabase id) · email text UNIQUE lowercased · name text
             · email_verified_at NULL · terms_accepted_at NULL · created_at · updated_at
workspaces   id uuid PK · name text (1–100) · created_by FK users · created_at
roles        id uuid PK · workspace_id NULL (NULL = system) · key text · name text
             · permissions text[] · UNIQUE(workspace_id, key)
memberships  id uuid PK · workspace_id FK CASCADE · user_id FK users · role_id FK roles
             · rules jsonb DEFAULT '{}' · status text ('active'|'removed')
             · last_used_at NULL · joined_at · created_at · UNIQUE(workspace_id, user_id)
invites      id uuid PK · workspace_id FK · email text lowercased · name text · role_id FK
             · rules jsonb · token_hash text UNIQUE · status ('pending'|'accepted'|'revoked')
             · invited_by FK users · expires_at · accepted_at NULL · created_at
             · partial UNIQUE(workspace_id, email) WHERE status='pending'
```
- No FK to `auth.users` (portability).
- `joined_at` = R1 cutoff (chats created before it hidden when R1 off).

### Permission keys `[PROPOSED]`
| Key | Rule | Sales default |
|---|---|---|
| `chats.view_history` | R1 | on |
| `chats.reply` | R2 | on |
| `chats.assign_others` | R3 | off |
| `contacts.view_phone` | R4 | on |
| `contacts.export` | R5 | off |
| `campaigns.manage` | R6 | off |
| `agents.edit` | R7 | off |
| `files.upload` | R8 | off |
| `channels.manage` | R9 | off |
| `members.manage`, `settings.manage`, `ai.toggle_account` | owner only | — |
- Always allowed to all members: view chats, claim, toggle AI on own/claimed chat (roles.md).
- `rules` jsonb shape: `{"R1":true,"R6":false,...}`; missing key → role default.

## API endpoints

`/api/v1`, JSON, `Authorization: Bearer <supabase token>`. Error body: `{ "error", "message", "fields"? }`.

### `POST /api/v1/workspaces` (`[CONFIRMED]` path + `name`)
```json
// req
{ "name": "Al Noor Mobiles", "accepted_terms": true }
// 201
{ "id": "6f1c…", "name": "Al Noor Mobiles", "role": "owner", "created_at": "2026-12-21T10:00:00Z" }
```
1. Auth dep (D1, D2). 2. Name 1–100 trimmed; terms true. 3. Tx: workspace + owner membership (`last_used_at`=now); set `terms_accepted_at`. 4. Same user+name ≤60 s → existing, `200`.

### `GET /api/v1/me` (`[CONFIRMED]` shape top level)
```json
{
  "user": { "id": "…", "name": "Ashwin", "email": "a@x.ae", "email_verified": true },
  "workspaces": [
    { "id": "6f1c…", "name": "Al Noor Mobiles", "role": "owner", "status": "active",
      "last_used_at": "2026-12-21T10:00:00Z",
      "permissions": ["chats.reply", "contacts.export", "…"] }
  ]
}
```
- Only `memberships.status='active'`. Sorted `last_used_at DESC NULLS LAST, joined_at`.
- `status` from platform-admin (`active`|`blocked`); default `active` until change 14.

### `PUT /api/v1/me/current-workspace`
```json
// req
{ "workspace_id": "6f1c…" }
// 204
```
Sets `last_used_at`=now. Non-member → `404`.

### Team (`members.manage` required)
```
GET    /api/v1/workspaces/{wid}/members
POST   /api/v1/workspaces/{wid}/invites
POST   /api/v1/workspaces/{wid}/invites/{id}/resend
DELETE /api/v1/workspaces/{wid}/invites/{id}            → revoke
PATCH  /api/v1/workspaces/{wid}/members/{id}            → role, rules
DELETE /api/v1/workspaces/{wid}/members/{id}            → remove
GET    /api/v1/invites/{token}                          → public preview
POST   /api/v1/invites/{token}/accept                   → logged-in, email must match
```
```json
// GET members 200
{ "members": [
  { "id": "m1", "user_id": "u1", "name": "Sara", "email": "sara@x.ae", "role": "sales",
    "status": "active", "rules": {"R1":true,"R2":true,"R3":false,"R4":true,"R5":false,"R6":false,"R7":false,"R8":false,"R9":false},
    "joined_at": "…" } ],
  "invites": [ { "id": "i1", "name": "Omar", "email": "omar@x.ae", "role": "sales", "expires_at": "…" } ] }
// POST invites req
{ "name": "Omar", "email": "omar@x.ae", "role": "sales", "rules": { "R6": true } }
// POST invites 201
{ "id": "i1", "status": "pending", "expires_at": "2026-12-28T10:00:00Z" }
// GET /invites/{token} 200
{ "workspace_name": "Al Noor Mobiles", "email": "omar@x.ae", "name": "Omar", "has_account": false }
// PATCH member req
{ "role": "sales", "rules": { "R3": true } }
```
Accept: token valid, pending, not expired; caller email == invite email → tx: membership (role, rules, `joined_at`=now, `last_used_at`=now), invite accepted → `200 {"workspace_id"}`.

### Errors `[PROPOSED]`
| Status | `error` | When |
|---|---|---|
| 401 | `unauthorized` | missing/invalid/expired token |
| 403 | `forbidden` | missing permission; body has `permission` |
| 404 | `not_found` | not a member / other business id |
| 409 | `already_member` | invite for active member |
| 409 | `last_owner` | remove/demote last owner |
| 409 | `email_mismatch` | accept with different email |
| 410 | `invite_expired` | expired/revoked/used |
| 422 | `validation_error` | bad input; `fields` |
| 429 | `rate_limited` | >10 businesses/user/hour; >20 invites/business/hour |

### Dependencies (for all changes)
- `get_current_user()` → `CurrentUser(id, email, name, email_verified)`.
- `get_membership(workspace_id)` → active membership or `404`.
- `require_permission("key")` → membership or `403`.
- `effective_permissions(membership) -> set[str]`.

## Ports and adapters
```
app/ports/auth.py                  AuthProvider.verify_token(token) -> AuthUser; raises InvalidToken
                                   AuthAdmin.send_invite(email, redirect_url) / send_magic_link(email, redirect_url)
app/adapters/auth/supabase.py      JWKS cache; PyJWT exp/iss/aud="authenticated"; admin API via service key (server only)
app/adapters/auth/fake.py          test tokens; records sent invites
```

## Screens and states

**`/signup`** `[CONFIRMED]` fields
- Google → `signInWithOAuth({provider:"google", redirectTo:"/auth/callback"})`.
- Form: name, business name, email, password, Terms, "Create account". States: idle · submitting · field errors · "email has account → Log in" · network toast.
- Submit: `signUp` → `POST /workspaces` → `/onboarding`. `[PROPOSED]` workspace call fails → `/signup/business` prefilled.

**`/signup/business`**: name + Terms `[PROPOSED]` + Continue. Has business → redirect.

**`/login`** `[CONFIRMED]` methods: Google button · email · password · "Log in" · "Forgot password?" · "Create account" link. States: idle · submitting · generic error · network toast.

**`/auth/callback`**: exchange code → session → `GET /me` → landing rules (spec). Pending invite token in state → accept first.

**Landing**: `workspaces` empty → `/signup/business`; else → `/w/{last_used}/inbox` (inbox = change 4; until built, placeholder).

**Top bar switcher**: current business name ▾ → list (name, role) → pick → `PUT /me/current-workspace` → `/w/{id}/inbox`. Hidden if one business `[PROPOSED]`. "Log out" in user menu → `signOut({scope:"local"})` → `/login`.

**`/forgot-password`**: email → `resetPasswordForEmail(email,{redirectTo:"/reset-password"})` → "If an account exists, we sent a link." Resend cooldown 60 s.

**`/reset-password`**: new password ≥8 + confirm → `updateUser({password})` → landing. Invalid/expired → error + "Send a new link".

**`/w/{wid}/settings/team`** (`members.manage`): members table (name, email, role, status, joined) · pending invites (resend, revoke) · "Invite" dialog (name, email, role, R1–R9 switches with defaults) · member drawer (role, R1–R9 switches, Remove). Empty: "Only you so far. Invite your sales team."

**`/invite/{token}`**: shows business + email. No account → set password (≥8) or Google (must be same email). Has account → "Log in to accept". Expired → message. Wrong email logged in → "Log out and use omar@x.ae".

**Banner**: unverified → "Verify your email. Resend" (60 s cooldown).

## Background jobs

None. Supabase sends all emails.

## Errors and edge cases

- Existing email on signup: Supabase may fake success. Confirm behaviour under D4 at setup.
- Google email = password account: linked (D3).
- Removed member logged in: next request `404` → app reloads `/me` → landing.
- Member in 0 active businesses after removal → `/signup/business` (can create own).
- All memberships of blocked businesses → "Business suspended" screen (change 14).
- Invite accepted with Google of different email → `409 email_mismatch`.
- Invite to email that has pending invite → resend existing (no duplicate).
- Demote self when last owner → `409 last_owner`.
- Rule change takes effect next request (permissions read per request, no cache).
- Unicode (Arabic) names allowed.

## Security

- Verify signature, exp, iss, aud every request. No tokens in URLs/logs (invite token hashed in DB, sent only in email).
- Service-role key: API server only, used for invites. Never in browser.
- All workspace queries filter by membership; non-member → 404 (never 403, hides existence).
- Rate limits: Supabase for auth; ours for create business + invites.
- Passwords never reach our API.

## Manual steps

1. Supabase dev project (shared) + later prod; region `[PROPOSED]` Mumbai.
2. Google OAuth client; Supabase callback URL; id/secret into Supabase.
3. Auth: min password 8; site + redirect URLs (`/auth/callback`, `/reset-password`, `/invite/*`); D4; sessions D9; email templates (invite, reset) with product name.
4. Env: Supabase URL, anon key, JWKS URL, service key (api only), `DATABASE_URL`.
5. `alembic upgrade head` (seeds system roles).

## AI-assistant steps

1. Read design, specs, roles.md, 0008, 0009.
2. Failing scenario tests first (`FakeAuthProvider`, local Postgres).
3. Order: port/adapters → migration + seed → auth deps → workspaces → me/switch → permissions → team/invites.
4. Pages (shadcn/ui), Vitest per state, Playwright: email signup, login, invite accept.
5. Expose `get_membership`, `require_permission` and the D6 path convention in `apps/api/app/modules/identity/README.md` for other changes.

## Cross-spec assumptions

- `conversations` (change 4): has `created_at`, `assigned_to` (FK memberships or users); inbox applies R1 cutoff via `memberships.joined_at`; member removal unassigns chats (inbox exposes `unassign_all(membership_id)` or identity calls it).
- Inbox (4), contacts (5), campaigns (10), agents/playground (6–8), channels (3) call `require_permission` with keys above.
- `workspaces.status` / blocked handling added by `platform-admin` (14); `/me` reads it.
- Seat limits: `plans-and-usage` (11) checks `seats.max` on invite.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| 1 | D1 token check | Local JWKS, 10 min cache |
| 2 | D2 users row | Lazy upsert |
| 3 | D3 linking | Supabase auto-linking |
| 4 | D4 confirm email | Not required for login |
| 5 | D5 web session | `@supabase/ssr` cookies, Bearer |
| 6 | D6 path convention | `/api/v1/workspaces/{id}/…`, web `/w/{id}/…` |
| 7 | D7 invite mechanism | `invites` row + Supabase invite/magic link |
| 8 | D8 rules storage | `memberships.rules` jsonb overrides |
| 9 | D9 session config | No time-box/inactivity timeout |
| 10 | D10 multiple owners | Yes |
| 11 | Columns | As Data model |
| 12 | Permission keys | As table |
| 13 | FK to `auth.users` | None |
| 14 | Terms storage | `terms_accepted_at` |
| 15 | Name length | 1–100 |
| 16 | Double submit | Same user+name ≤60 s → existing |
| 17 | Error codes | As table |
| 18 | Rate limits | 10 businesses/user/h; 20 invites/business/h |
| 19 | Workspace call fails | → `/signup/business` prefilled |
| 20 | Terms on `/signup/business` | Yes |
| 21 | Resend cooldowns | 60 s |
| 22 | Region | Mumbai |
| 23 | Invite expiry | 7 days |
| 24 | Switcher with one business | Hidden |
| 25 | Logout scope | This device only |
| 26 | Removed member | Soft (`status='removed'`), re-invite allowed |
| 27 | Non-member response | 404 not 403 |
