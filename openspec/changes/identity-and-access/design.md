# Design: identity-and-access

> Docs: see [proposal](proposal.md).

Behaviour here = `[CONFIRMED]` in docs unless marked. Column names, error codes, internal shapes = `[PROPOSED]` developer detail. Product-facing `[PROPOSED]` items are in Values to confirm.

## Decisions

- `[CONFIRMED]` Supabase Auth: Google + email/password; same email = same account. Browser → Supabase for auth, then our API. Supabase Postgres used as plain Postgres.
- `[CONFIRMED]` Email verification doesn't block; banner until verified; Google = verified. Why: no lost signups.
- `[CONFIRMED]` One owner per business (owner = "admin" in all specs). Everyone else = salesperson with permissions.
- `[CONFIRMED]` Invited people join with **Google only**. Why: no default passwords to leak.
- `[CONFIRMED]` Invite emails + Supabase auth emails go through Brevo.
- `[CONFIRMED]` Remove = soft delete, reversible. Why: a mistake can be undone.
- `[PROPOSED]` T1: verify JWT locally with the project's JWKS, cached 10 min. Why: no call to Supabase per request.
- `[PROPOSED]` T2: `users` row upserted on the first API call. Why: no trigger inside Supabase; keeps the DB portable.
- `[PROPOSED]` T3: web session via `@supabase/ssr` cookies; Bearer token to the API.

## Shared conventions (all changes)

- Paths: `/api/v1/workspaces/{wid}/…`. Not a member → `404` (never reveals that the business exists).
- Error body: `{ "error": "<code>", "message": "<text shown to the user>", "fields"?: {} }`. Messages follow [ux-messages](../../../docs/product/ux-messages.md): what happened + what to do next.
- Lists: `{ "items": […], "next_cursor": "…"|null }` `[PROPOSED]`. Why: one shape, so the web needs one paging helper. Times: UTC ISO 8601; the web shows them in the business timezone.
- Missing permission → `403 forbidden` + `permission`.
- Permissions read per request, no cache. Why: a change by the admin works at once.

## Data model

```
users        id uuid PK (= Supabase id) · email UNIQUE lowercased · name · email_verified_at NULL · terms_accepted_at NULL
workspaces   id · name (1–100) · timezone text DEFAULT 'Asia/Dubai' · owner_id FK users · created_at
memberships  id · workspace_id FK · user_id FK · role ('owner'|'sales') · permissions jsonb
             · status ('active'|'removed') · joined_at · last_used_at NULL · last_active_at NULL · removed_at NULL
             UNIQUE(workspace_id, user_id) · UNIQUE(workspace_id) WHERE role='owner'
invites      id · workspace_id FK · email lowercased · permissions jsonb · token_hash UNIQUE
             · status ('pending'|'accepted'|'cancelled') · email_failed bool DEFAULT false · invited_by · expires_at (+7 days) · created_at
             UNIQUE(workspace_id, email) WHERE status='pending'
```

### Permission keys

| Key | Rule | Default |
|---|---|---|
| `chats.view_history` | R1: chats from before `joined_at` | on |
| `chats.reply` | R2 | on |
| `chats.assign_others` | R3 | off |
| `contacts.view_phone` | R4 | on |
| `contacts.export` | R5 | off |
| `campaigns.manage` | R6 | off |
| `agent.edit` | R7: playground, playbook | off |
| `files.upload` | R8 → see V1 | off |
| `channels.manage` | R9 | off |
| `dashboard.view` | R10 | off |
| `knowledge.edit` | Edit knowledge | off |
| `offers.edit` | Edit offers | off |
| `contacts.delete` | Delete contacts | off (V2) |

Owner has all, plus owner-only: team, business settings, AI controls, tags, contact fields, birthday offer.

## API endpoints

| Method | Path | Who | Notes |
|---|---|---|---|
| POST | `/api/v1/workspaces` `{name, accepted_terms}` | logged in | `201 {id, name, role}`; creates owner membership in the same transaction |
| GET | `/api/v1/me` | logged in | `{user:{id,name,email,email_verified,is_platform_admin}, workspaces:[{id,name,role,status,timezone,permissions[],last_used_at}]}` |
| PUT | `/api/v1/me/current-workspace` `{workspace_id}` | member | sets `last_used_at` |
| PATCH | `/workspaces/{wid}` `{name?, timezone?}` | owner | IANA timezone |
| GET | `/workspaces/{wid}/members` | owner | `{members:[{id,name,email,role,status,last_active_at,permissions,assigned_chats}], invites:[{id,email,status,expires_at,email_failed}], seats:{used,limit}}` `[PROPOSED]` fields: `assigned_chats` for the remove confirm (0 until unified-inbox 4.1), `email_failed` for "Email not sent. Resend" |
| GET | `/workspaces/{wid}/members/names` | member | `{items:[{id,name}]}`, active only, no emails `[PROPOSED]`. Why: the inbox "assigned person" filter and assign menu need names, and `/members` is owner only |
| POST | `/workspaces/{wid}/invites` `{email, permissions?}` | owner | `201`; sends the email |
| POST | `/workspaces/{wid}/invites/{id}/resend` | owner | new token, 7 days again |
| DELETE | `/workspaces/{wid}/invites/{id}` | owner | cancel |
| PATCH | `/workspaces/{wid}/members/{id}` `{permissions}` | owner | `permissions`, here and everywhere: list of the keys that are on. Send the whole list `[PROPOSED]` |
| DELETE | `/workspaces/{wid}/members/{id}` | owner | soft delete; unassigns chats |
| POST | `/workspaces/{wid}/members/{id}/restore` | owner | permissions back, chats not |
| GET | `/api/v1/invites/{token}` | public | `{workspace_name, email}` |
| POST | `/api/v1/invites/{token}/accept` | logged in | `{id, name, role}` of the business `[PROPOSED]` |

## Screens and states

- **`/signup`**: "Continue with Google"; or full name, business name, email, password (≥ 8), Terms. States: idle, submitting, field errors, "This email already has an account. Log in."
- **`/signup/business`**: new Google user → "What's your business name?".
- **`/login`**: Google, email + password, "Forgot password?". Wrong login → "Email or password is incorrect."
- **`/forgot-password`**, **`/reset-password`**: Supabase email → new password → business opens.
- **Top bar**: business switcher (last used first), user menu, Log out (this device only).
- **`/w/{wid}/settings/business`**: name, timezone.
- **`/w/{wid}/settings/team`**: seats "5 of 20"; table name · email · last active; Invite dialog; pending invites with Resend / Cancel; permission switches per person; Remove; removed people with Restore.
- **`/invite/{token}`**: business name + "Sign in with Google" only.
- **Banner**: "Verify your email. Resend".

| Action | Message |
|---|---|
| Invite sent | "Invitation sent to sara@x.ae. It expires in 7 days." |
| Seats full | "You've reached 20 team members. Remove a member, or contact us to add more." |
| Remove (confirm) | "Remove Ahmed? Their 12 chats will become unassigned. You can restore Ahmed later." |
| Restore | "Ahmed is back with the same permissions. Their old chats were not reassigned." |
| Wrong Google account | "You're signing in as a@x.com, but this invite is for b@y.com. Sign in with b@y.com." |
| Invite expired / cancelled | "This invitation is no longer valid. Ask your admin for a new one." |

## Background jobs

- `email.send_invite(invite_id)`: Brevo, 3 tries. Why a job: a Brevo outage must not fail the click. Final failure → invite row shows "Email not sent. Resend".

## Errors and edge cases

- `403 google_required` (accept after a password login), `409 owner_protected` `[PROPOSED]`, `409 already_member`, `409 email_mismatch`, `410 invite_invalid`, `403 limit_reached`, `422 validation_error`.
- Invite to an email with a pending invite → resend it, no second row.
- Invite to a removed member → `409 member_removed` + `member_id`; the web offers Restore `[PROPOSED]`.
- Double-click on create business (same user + name ≤ 60 s) → returns the first one.
- Removed person still logged in → next request `404` → app reloads `/me` and opens another business or `/signup/business`.
- The owner can't be removed.

## Security

- Check signature, expiry, issuer, audience on every request. Passwords never reach our API.
- Invite token stored hashed; never logged. Service keys only on the server.

## Manual steps

1. Supabase dev project: Google provider, min password 8, redirect URLs, no session time limit, Brevo SMTP.
2. Google OAuth client. 3. Brevo API key + sender domain. 4. Env names in README.

## AI-assistant steps

1. Read this design, specs, docs above. 2. Scenario tests first (`FakeAuthProvider`, `FakeEmailSender`, local Postgres). 3. Order: migration → auth → businesses → permissions → team → web.

## Cross-spec assumptions

- `unified-inbox` gives `unassign_all(membership_id) -> int` and applies R1 with `joined_at`.
- `plans-and-usage` gives `require_limit(wid, "members")`. `platform-admin` sets `workspaces.status`.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| V1 | R8 "upload files" and the "instructions" part of R7 overlap with the newer "Edit knowledge" | "Edit knowledge" replaces them; R7 keeps playground + playbook |
| V2 | "Delete contacts" default | off |
| V3 | Pending invites count as seats | yes, so 20 can't be exceeded when all accept |
| V4 | Business created only after Terms ticked for Google signups too | yes |
