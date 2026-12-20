# Design: platform-ops

> Docs: [Notifications](../../../docs/product/features/notifications.md) · [Meta compliance](../../../docs/integrations/meta/compliance.md) · [setup-foundation](../setup-foundation/design.md)

`[CONFIRMED]` = PM decided. `[PROPOSED]` = awaiting PM; all in Values to confirm.

## Decisions

- `[CONFIRMED]` PWA push to salespeople, e.g. handover, assignment to them.
- `[CONFIRMED]` Data deletion callback + privacy policy URL (Meta rule; rule list itself is `[PROPOSED]` in compliance.md).
- `[CONFIRMED]` Jobs = Procrastinate; live = SSE `publish()`; separate apps.
- `[PROPOSED]` P1: audited actions = list below.
- `[PROPOSED]` P2: admins see an audit log page in Settings (read-only).
- `[PROPOSED]` P3: audit retention 1 year, then deleted by daily job.
- `[PROPOSED]` P4: push events v1 = `chat_handover`, `chat_assigned` only.
- `[PROPOSED]` P5: unassigned handover → push to all members of business.
- `[PROPOSED]` P6: in-app bell list kept (notifications table), per business.
- `[PROPOSED]` P7: per-user on/off per event type (push only; in-app always).
- `[PROPOSED]` P8: notification retention 90 days.
- `[PROPOSED]` P9: Web Push with VAPID via `pywebpush`; one key pair per environment.
- `[PROPOSED]` P10: ask push permission after first login on a button click ("Enable notifications"), never on page load.
- `[PROPOSED]` P11: data deletion = delete messages, anonymise contact (name → "Deleted user", phone/email/username null) for channel identities matching the Meta user id; delete channel accounts connected by that Meta user (tokens).
- `[PROPOSED]` P12: deletion processed within 24 h by job (immediately enqueued).
- `[PROPOSED]` P13: Sentry (free tier) for api, worker, web.
- `[PROPOSED]` P14: uptime monitor = free external service (e.g. UptimeRobot / Better Stack) every 1 min; alert after 2 fails.
- `[PROPOSED]` P15: alert channel = email to team (Slack/WhatsApp later).
- `[PROPOSED]` P16: logs = JSON to stdout; host collects (Render/AWS).

## Data model

Columns `[PROPOSED]`:

```
audit_log        id uuid PK · workspace_id FK NULL (NULL = platform-level) · actor_user_id FK NULL (NULL = system/AI)
                 · actor_type text ('user'|'ai'|'system'|'meta') · action text · target_type text · target_id uuid NULL
                 · metadata jsonb · ip inet NULL · created_at
                 INDEX (workspace_id, created_at desc), (workspace_id, action)
push_subscriptions id uuid PK · user_id FK · endpoint text UNIQUE · p256dh text · auth text
                 · user_agent text · created_at · last_success_at NULL
notifications    id uuid PK · workspace_id FK · user_id FK · type text · title text · body text
                 · data jsonb ({conversation_id,…}) · read_at NULL · created_at
                 INDEX (user_id, workspace_id, created_at desc)
notification_preferences user_id FK · type text · push_enabled bool default true · PK(user_id, type)
deletion_requests id uuid PK · meta_user_id text · confirmation_code text UNIQUE (16 chars, random)
                 · status text ('pending'|'completed'|'failed') · requested_at · completed_at NULL · error NULL
```
- `push_subscriptions` + preferences are per user, not per business (device belongs to person).
- `deletion_requests` has no `workspace_id` (spans businesses; platform-level).

Audited actions (P1):
| Action | From module |
|---|---|
| `member.invited` / `member.removed` / `member.rules_changed` | identity-and-access |
| `channel.connected` / `channel.disconnected` | meta-channel-connection |
| `ai.account_toggled` / `ai.platform_toggled` / `ai.chat_toggled` / `ai.hours_changed` | ai-agent-runtime |
| `agent.published` | playground |
| `contacts.exported` / `contacts.imported` / `contact.deleted` | contacts |
| `campaign.sent` / `campaign.scheduled` | campaigns |
| `llm.provider_changed` | ai-agent-runtime |
| `data_deletion.completed` | platform-ops |

Service signatures:
```python
audit.record(session, *, workspace_id, actor_user_id, actor_type, action, target_type, target_id, metadata) -> None
notify(session, *, workspace_id, user_ids: list[UUID], type, title, body, data) -> None  # rows + enqueue push.send
```

## API endpoints

`/api/v1`, JSON, Bearer token (except Meta callback/status).

### Audit
`GET /workspaces/{id}/audit-log?cursor=&action=&actor_user_id=&limit=50`
```json
{ "items": [ { "id": "…", "actor": {"type": "user", "id": "…", "name": "Sara"},
  "action": "ai.platform_toggled", "target": {"type": "channel_account", "id": "…"},
  "metadata": {"from": true, "to": false}, "created_at": "2026-12-21T10:00:00Z" } ],
  "next_cursor": "…" }
```

### Push
- `GET /push/vapid-public-key` → `{"key": "BExx…"}`
- `POST /push/subscriptions` `{ "endpoint": "https://fcm…", "keys": {"p256dh": "…", "auth": "…"} }` → `201|200 {"id": "…"}`
- `DELETE /push/subscriptions` `{ "endpoint": "…" }` → `204`
- `GET /me/notification-preferences` → `{ "chat_handover": true, "chat_assigned": true }`
- `PUT /me/notification-preferences` same body → `200`

### Notifications
- `GET /workspaces/{id}/notifications?cursor=&limit=30`
```json
{ "items": [ { "id": "…", "type": "chat_handover", "title": "Handover: Ahmed K.",
  "body": "Customer wants a bulk price", "data": {"conversation_id": "…"},
  "read_at": null, "created_at": "…" } ], "unread_count": 4, "next_cursor": null }
```
- `POST /workspaces/{id}/notifications/read` `{ "ids": ["…"] }` or `{ "all": true }` → `200 {"unread_count": 0}`
- SSE event: `notification.created` `{ "id": "…", "type": "…" }` (only to the recipient user; `publish` filtered by workspace + user).

Push payload (to service worker):
```json
{ "title": "Handover: Ahmed K.", "body": "Customer wants a bulk price",
  "url": "/inbox/<conversation_id>", "workspace_id": "…", "notification_id": "…" }
```

### Meta data deletion
- `POST /meta/data-deletion` (form `signed_request=<sig>.<payload>`; HMAC-SHA256 with app secret; payload `user_id`)
  → `200 { "url": "https://<web>/data-deletion/status?code=AB12CD34EF56GH78", "confirmation_code": "AB12CD34EF56GH78" }`
- `GET /meta/data-deletion/{code}` → `{ "status": "completed", "requested_at": "…", "completed_at": "…" }`

Errors:
| Status | `error` | When |
|---|---|---|
| 400 | `invalid_signature` | bad `signed_request` |
| 401 | `unauthorized` | no/invalid token |
| 403 | `forbidden` | sales on audit log |
| 404 | `not_found` | not a member / unknown code |
| 422 | `validation_error` | bad body |
| 500 | `internal_error` | unhandled; has `request_id` |

## Screens and states

- **Bell (top bar)**: unread badge; dropdown list; click → mark read + open chat (switch business if needed). States: empty "No notifications", loading, error.
- **Enable notifications banner** (P10): shown until granted/dismissed; denied → hint how to enable in browser. iOS: only after "Add to Home Screen" (iOS 16.4+) → show install hint.
- **Settings → Notifications**: toggles per event type; "This device: enabled/disabled".
- **Settings → Audit log** (admin): table (time, who, action, target), filters action/person, "Load more".
- **`/data-deletion/status?code=`** (public): status text only.
- **Service worker** `sw.js`: `push` → showNotification; `notificationclick` → focus/open `url`.

## Background jobs

| Job | Trigger | Notes |
|---|---|---|
| `push.send(subscription_id, notification_id)` | `notify()` | 3 retries on 5xx/timeout; 404/410 → delete subscription |
| `data_deletion.process(request_id)` | callback | idempotent; status completed/failed |
| `ops.retention` | daily 03:00 Asia/Dubai | delete audit >1 y, notifications >90 d |

## Errors and edge cases

- User in several businesses: push includes `workspace_id`; click switches business.
- User removed from business → no new notifications for it; old rows kept until retention.
- Same person on 3 devices → 3 pushes.
- Push payload ≤ 4 KB; body truncated to 120 chars.
- Deletion for unknown Meta user id → completed with nothing deleted (still return code; Meta requires it).
- Audit write failure → whole action fails (same tx).

## Security

- Audit rows immutable: no update/delete endpoint; only retention job deletes.
- Notifications filtered by `user_id` + `workspace_id`; membership check.
- Meta callback: constant-time signature compare; app secret from env; status page shows no personal data.
- No message text/tokens in logs or Sentry (`before_send` scrubber); push body contains reason/contact name only.
- VAPID private key from env only.

## Manual steps

1. Generate VAPID keys per env (`vapid --gen` or `py_vapid`), set `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT=mailto:<team mail>`.
2. Meta App Dashboard → Settings → Basic: set Data Deletion Callback URL `https://<api>/api/v1/meta/data-deletion` and Privacy Policy URL (Verde provides policy page).
3. Create Sentry projects (api, web); set `SENTRY_DSN` per app.
4. Create uptime monitor on `https://<api>/health`, 1-min interval, alert email.
5. Test push on Android Chrome, desktop Chrome, iOS home-screen PWA.

## AI-assistant steps

1. Tests first per scenario (fake push sender port, fake clock).
2. Migrations for 5 tables.
3. `modules/ops/audit.py`, `modules/ops/notifications.py` (service + router), `modules/ops/data_deletion.py`.
4. Jobs in `jobs/` registry; retention cron.
5. Request-id middleware + JSON logging + Sentry init with scrubber.
6. Web: service worker, subscribe flow, bell, settings pages.

## Cross-spec assumptions

- identity-and-access: roles `owner|admin|sales` checkable; membership check helper.
- unified-inbox: calls `notify()` on assignment; owns conversations; provides contact name for push.
- ai-agent-runtime: calls `notify()` on handover with reason; calls `audit.record()` for AI switches.
- contacts: provides `anonymise_by_meta_user(meta_user_id)` used by deletion job.
- meta-channel-connection: provides `delete_accounts_connected_by(meta_user_id)`; `channel_identities.external_user_id`.
- setup-foundation: `publish()` supports per-user targeting (or event carries `user_id` and client filters).
- All modules call `audit.record()` for actions in P1 table.

## Values to confirm

| # | Value | Proposed |
|---|---|---|
| P1 | Audited actions | Table above |
| P2 | Audit log visible to admins | Yes, Settings page |
| P3 | Audit retention | 1 year |
| P4 | Push events v1 | handover, assigned |
| P5 | Unassigned handover recipients | All members |
| P6 | In-app bell list | Yes |
| P7 | Per-user preferences | Push on/off per type |
| P8 | Notification retention | 90 days |
| P9 | Push tech | Web Push VAPID, pywebpush |
| P10 | Permission prompt | On button click |
| P11 | What deletion removes | Messages deleted, contact anonymised, tokens deleted |
| P12 | Deletion SLA | ≤24 h |
| P13 | Error tracker | Sentry free |
| P14 | Uptime | External, 1 min, 2 fails |
| P15 | Alert channel | Email |
| P16 | Logs | JSON stdout |
| P17 | Push body length | 120 chars |
| P18 | Push retries | 3 |
| P19 | Retention job time | 03:00 Asia/Dubai |
