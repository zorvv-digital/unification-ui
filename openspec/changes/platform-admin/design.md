# Design: platform-admin

> Docs: see [proposal](proposal.md). Shared conventions: [identity-and-access](../identity-and-access/design.md#shared-conventions-all-changes).

Behaviour = `[CONFIRMED]` in docs unless marked. Columns, paths = `[PROPOSED]` developer detail.

## Decisions

- `[CONFIRMED]` Only the Verde/Zorvv team opens it. No customer chats in it. Why: they are the business's private data.
- `[CONFIRMED]` Block stops AI and campaigns, shows a message to the team, deletes nothing.
- `[CONFIRMED]` AI replies this month shown because AI use is unlimited and we pay for it.
- `[PROPOSED]` T1: access = `users.is_platform_admin`, set by a command line script only. Why: nobody can grant it from the app.
- `[PROPOSED]` T2: others get `404` on `/admin`. Why: hides that it exists.
- `[PROPOSED]` T3: block checked in one place, `get_membership`, and by every sending job. Why: no endpoint can forget it.

## Data model

```
users       + is_platform_admin bool DEFAULT false
workspaces  + status ('active'|'blocked') DEFAULT 'active' · blocked_at NULL · blocked_by NULL
```
Limits: `workspace_limits` in [plans-and-usage](../plans-and-usage/design.md).

## API endpoints

Platform admins only.

| Method | Path | Notes |
|---|---|---|
| GET | `/api/v1/admin/workspaces?q=&cursor=` | search by business name or owner email |
| GET | `/api/v1/admin/workspaces/{id}/limits` | `{"members": {"used": 5, "limit": 20}, …}` per key `[PROPOSED]` |
| PUT | `/api/v1/admin/workspaces/{id}/limits` `{"members": 40}` | whole numbers ≥ 0 |
| POST | `/api/v1/admin/workspaces/{id}/block` · `/unblock` | |

```json
{ "id": "w1", "name": "Zorvv Electronics", "owner_email": "owner@example.com", "members": {"used": 5, "limit": 20},
  "ai_replies_this_month": 12400, "channels": {"connected": 3, "disconnected": ["whatsapp"]}, "status": "active" }
```

Blocked business, any `/workspaces/{wid}/…` call by its members: `403 workspace_blocked` `[PROPOSED]`. Why: the web must tell "blocked" from "not a member" (`404`).

## Screens and states

- **`/admin`**: search, table, row menu: Change limits · Block / Unblock. Channels: "3 connected" or "⚠ WhatsApp disconnected". Empty search: "No business matches."
- **Change limits** dialog: each limit with current use.
- **Blocked business, every page**: "Your account is blocked. Contact us."

| Action | Message |
|---|---|
| Block (confirm) | "Block Verde Perfumes? AI and campaigns stop, and the team can't use the app. Nothing is deleted." |
| Unblock | "Verde Perfumes is active again." |
| Limits saved | "Zorvv Electronics can now have 40 members." |

## Background jobs

None. AI reply, campaign and birthday jobs check `status` right before sending.

## Errors and edge cases

- Customer messages during a block are still saved. Why: nothing is lost; Meta expects us to accept them.
- After unblock: AI answers only new messages; a scheduled campaign whose time passed goes back to draft `[PROPOSED]`.
- Block while a campaign is sending → stops before the next message.
- A person in a blocked and an active business can still use the active one.
- Month = calendar month, Dubai time.

## Security

- `is_platform_admin` checked on every request. Only this module reads across businesses, and it returns counts and settings, never messages or contacts.

## Manual steps

1. Run `uv run python -m app.cli make-platform-admin <email>` per environment.

## AI-assistant steps

1. Scenario tests first. 2. Migration + script → access check → block check → list → limits → web.

## Cross-spec assumptions

- `/me` returns `is_platform_admin` and business `status`. `count_usage(wid, 'ai_reply', …)` from plans-and-usage. Channel status from `meta-channel-connection`.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| V1 | Can the team of a blocked business still open old chats? | No: only the blocked message is shown |
| V2 | Contact shown in "Contact us" | one support email or WhatsApp number, to be given by the PM |
