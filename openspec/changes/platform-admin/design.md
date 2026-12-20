# Design: platform-admin

> Docs: [Platform admin](../../../docs/product/features/platform-admin.md) · [plans-and-usage](../plans-and-usage/design.md) · [identity-and-access](../identity-and-access/design.md)

## Decisions

- `[CONFIRMED]` Basic panel for Verde/Zorv: all businesses, see/change plan, block/unblock.
- `[PROPOSED]` D1: separate change (spec 14).
- `[PROPOSED]` D2: admin = `users.is_platform_admin`; set only by CLI `uv run python -m app.cli make-platform-admin <email>`. No UI to grant.
- `[PROPOSED]` D3: panel inside same web app at `/admin`; same Supabase login.
- `[PROPOSED]` D4: non-admin → `404` on admin routes.
- `[PROPOSED]` D5: block enforced in `get_membership` (one place) → `403 workspace_blocked` for all business endpoints except `GET /me`.
- `[PROPOSED]` D6: blocked: workers skip AI replies, campaign sends, outbound messages; webhooks still stored (no data loss).
- `[PROPOSED]` D7: every admin action → `audit_log` (change 13).
- `[PROPOSED]` D8: 2-step confirm on block (type business name).

## Data model
```
users       + is_platform_admin bool DEFAULT false
workspaces  + status text DEFAULT 'active' ('active'|'blocked') · blocked_at NULL · blocked_reason text NULL
            · blocked_by FK users NULL
```

## API endpoints

All require platform admin (D4).

### `GET /api/v1/admin/workspaces?q=&status=&plan=&expired=&page=1&page_size=50`
```json
{ "items": [
  { "id": "6f1c…", "name": "Al Noor Mobiles", "owner_email": "a@x.ae", "status": "active",
    "plan": "trial", "ends_at": "2027-01-04T00:00:00Z", "expired": false,
    "members": 3, "channels": 2, "created_at": "2026-12-21T10:00:00Z", "last_activity_at": "…" } ],
  "total": 1, "page": 1, "page_size": 50 }
```
- Sorted `created_at DESC`. `last_activity_at` = latest message (change 4) `[PROPOSED]`; null until change 4.

### `GET /api/v1/admin/workspaces/{id}`
```json
{ "id": "…", "name": "…", "status": "blocked", "blocked_reason": "…", "blocked_at": "…",
  "owners": [{ "name": "…", "email": "…" }],
  "subscription": { "plan": "standard", "starts_at": "…", "ends_at": "…" },
  "subscription_history": [{ "plan": "trial", "starts_at": "…", "ends_at": "…", "set_by": "admin@zorv" }],
  "usage": [{ "key": "ai_replies.monthly", "limit": 500, "used": 132 }],
  "channels": [{ "type": "whatsapp", "name": "+9715…", "status": "connected" }] }
```

### `PUT /api/v1/admin/workspaces/{id}/subscription`
```json
// req
{ "plan": "standard", "ends_at": "2027-12-31T23:59:59+04:00", "note": "Paid yearly, invoice 104" }
// 200 → new subscription
```
Tx: end active row, insert new (`starts_at`=now, `set_by`), audit.

### `POST /api/v1/admin/workspaces/{id}/block` · `POST …/unblock`
```json
// block req
{ "reason": "Meta policy violation" }
// 200
{ "status": "blocked" }
```

### `GET /api/v1/plans` (admin) → `[{ "key", "name" }]` for dropdown.

### Errors
| Status | `error` | When |
|---|---|---|
| 404 | `not_found` | non-admin, or unknown id |
| 422 | `validation_error` | past `ends_at`, empty reason, unknown plan |
| 409 | `already_blocked` / `not_blocked` | repeat action |
| 403 | `workspace_blocked` | (normal users) any endpoint of blocked business |

## Screens and states

- **`/admin`** list: search box, filters (status, plan, expired), table (name, owner, plan, ends, status badge, members, channels, created). Paginated. Empty: "No businesses match".
- **`/admin/w/{id}`** detail: header (name, status), owners, subscription card + "Change plan" dialog (plan dropdown, end date, note), history, usage bars, channels, "Block" (reason + type name to confirm) / "Unblock".
- Link to `/admin` in user menu only if `/me` returns `is_platform_admin: true` `[PROPOSED]`.
- **Suspended screen** (normal users) in `/w/{id}/*` when workspace status blocked.

## Background jobs

None. Workers (changes 6, 10, 3) check `workspaces.status` before acting.

## Errors and edge cases

- Block during a running campaign → remaining sends skipped (change 10 checks per batch).
- Admin is also a business member → normal app behaviour in their businesses.
- Last platform admin: no UI removal, so no lockout risk.
- Blocked business's Meta webhooks still accepted (Meta requires 200).

## Security

- Admin routes: platform admin check on every request; no caching.
- Panel reads cross-business data by design; only admin module may bypass workspace filter (explicit `admin_session`/repository).
- All actions audited (who, what, when, before/after).
- No impersonation.

## Manual steps

1. Run CLI to make first platform admin(s) per environment.

## AI-assistant steps

1. Read design, plans-and-usage design.
2. Tests first per scenario.
3. Migration → `require_platform_admin` dep → block check in `get_membership` → endpoints → pages.

## Cross-spec assumptions

- `identity-and-access`: `get_membership` gains blocked check; `/me` returns `is_platform_admin` and workspace `status`.
- `plans-and-usage`: `subscriptions`, `plans`, `check` for usage display.
- Change 13 `platform-ops`: `audit_log.record(actor, action, target, data)`.
- Changes 3, 6, 10: workers skip blocked businesses.
- Change 4: latest message time for `last_activity_at`; channel list from change 3 `channel_accounts`.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| 1 | D1 own change | Yes |
| 2 | D2 grant admin | CLI only |
| 3 | D3 location | Same web app `/admin` |
| 4 | D4 non-admin response | 404 |
| 5 | D5 block enforcement | In `get_membership` |
| 6 | D6 blocked effects | AI/campaigns/sends off; webhooks stored |
| 7 | D7 audit | All actions |
| 8 | D8 block confirm | Type business name |
| 9 | Page size | 50 |
| 10 | Plan definitions editing | Not in v1 (seed) |
| 11 | Impersonation | No |
| 12 | Notify owner on block | No email in v1 |
