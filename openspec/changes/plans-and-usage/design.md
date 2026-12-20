# Design: plans-and-usage

> Docs: [0004](../../../docs/decisions/0004-pricing-model.md) · [identity-and-access](../identity-and-access/design.md) · [setup-foundation](../setup-foundation/design.md)

## Decisions

- `[CONFIRMED]` Yearly pricing for now; may change. Code checks allowances, never plan names. Plans = data. Every billable action recorded. Billing parked.
- `[PROPOSED]` D1: one active `subscriptions` row per business; history kept (new row on change).
- `[PROPOSED]` D2: default plan on signup = `trial`, 14 days.
- `[PROPOSED]` D3: usage = append-only `usage_events`; totals by SUM over period (no counters table). Index makes it fast at our volume.
- `[PROPOSED]` D4: monthly keys reset on calendar month, Asia/Dubai.
- `[PROPOSED]` D5: expiry computed on read (`now > ends_at`), no job.
- `[PROPOSED]` D6: limit reached → `403 plan_limit` (not 402).
- `[PROPOSED]` D7: human replies never blocked (limits/expiry).
- `[PROPOSED]` D8: check-then-act, no locking; small overshoot (concurrent AI replies) accepted.

## Data model
```
plans              id uuid PK · key text UNIQUE ('trial','standard') · name · trial_days int NULL
                   · price_aed_yearly numeric NULL (display only) · is_default bool · active bool · created_at
plan_entitlements  plan_id FK · key text · value int NULL (NULL = unlimited; flags 0/1)
                   · PK(plan_id, key)
subscriptions      id uuid PK · workspace_id FK CASCADE · plan_id FK · status ('active'|'ended')
                   · starts_at · ends_at · set_by FK users NULL · note text NULL · created_at
                   · partial UNIQUE(workspace_id) WHERE status='active'
usage_events       id bigserial PK · workspace_id FK · key text · quantity int · occurred_at
                   · ref_type text NULL · ref_id uuid NULL · idempotency_key text UNIQUE NULL
                   · INDEX(workspace_id, key, occurred_at)
```

### Entitlement keys `[PROPOSED]` (values = `[OPEN]`, PM to set)
| Key | Kind | Period | Checked by | trial | standard |
|---|---|---|---|---|---|
| `seats.max` | limit | — | identity invite | 3 | OPEN |
| `channels.whatsapp.max` | limit | — | change 3 connect | 1 | OPEN |
| `channels.instagram.max` | limit | — | change 3 | 1 | OPEN |
| `channels.messenger.max` | limit | — | change 3 | 1 | OPEN |
| `ai_replies.monthly` | limit | month | change 6 | 500 | OPEN |
| `campaigns.enabled` | flag | — | change 10 | 1 | 1 |
| `campaign_messages.monthly` | limit | month | change 10 | 1000 | OPEN |
| `contacts.max` | limit | — | change 5 | 2000 | OPEN |
| `files.storage_mb` | limit | — | change 7 | 200 | OPEN |
- Usage-only keys (recorded, not limited yet): `llm_tokens.input`, `llm_tokens.output`, `wa_template_messages`.
- `used` for non-period limits = live count from owning table (seats, channels, contacts, files) via a registered counter function; period limits = SUM of `usage_events`.

## Service (python)
```
app/modules/billing/service.py
  get_subscription(workspace_id) -> Subscription(plan_key, status, starts_at, ends_at, expired: bool)
  check(workspace_id, key, amount=1) -> Check(allowed, limit, used)
  require(workspace_id, key, amount=1)  # raises PlanLimit -> 403
  record_usage(workspace_id, key, quantity=1, ref_type=None, ref_id=None, idempotency_key=None)
  register_counter(key, fn(workspace_id) -> int)  # owning modules register live counts
```
- Expired → `check` returns not allowed for keys in `EXPIRY_BLOCKED` = `ai_replies.monthly`, `campaign_messages.monthly`, `campaigns.enabled`, `channels.*.max`.

## API endpoints

### `GET /api/v1/workspaces/{wid}/plan` (`settings.manage`)
```json
{
  "plan": { "key": "trial", "name": "Trial" },
  "status": "active",
  "starts_at": "2026-12-21T00:00:00Z",
  "ends_at": "2027-01-04T00:00:00Z",
  "expired": false,
  "period": { "start": "2026-12-01T00:00:00+04:00", "end": "2027-01-01T00:00:00+04:00" },
  "entitlements": [
    { "key": "ai_replies.monthly", "limit": 500, "used": 132 },
    { "key": "campaigns.enabled", "limit": 1, "used": null },
    { "key": "seats.max", "limit": 3, "used": 2 }
  ]
}
```
- `/me` adds per workspace `"plan": {"key","expired"}` for banners `[PROPOSED]`.

### Errors
| Status | `error` | Body extra |
|---|---|---|
| 403 | `plan_limit` | `key`, `limit`, `used` |
| 403 | `plan_expired` | `key` |
| 403 | `forbidden` | `permission` |
| 404 | `not_found` | — |

## Screens and states

- **`/w/{id}/settings/plan`** (owner): plan name, end date, days left, table of limits with used/limit bars; "Contact us to upgrade/renew" (WhatsApp/email link `[OPEN]`). States: loading · ok · expired (red).
- **Banners** in app shell (owner only `[PROPOSED]`): ≤7 days to end → "Plan ends in N days"; expired → "Plan expired. AI and campaigns are paused."; AI cap reached → "AI reply limit reached this month."
- Limit hit in another screen → toast with `plan_limit` message ("Your plan allows 3 team members").

## Background jobs

None (D5). Usage recorded inline by callers (inside their own job/transaction).

## Errors and edge cases

- No active subscription (data bug) → treat as expired; log error.
- Plan changed mid-month → new limits apply immediately; used count unchanged.
- Downgrade below current usage (e.g. 5 seats, new max 3) → existing kept; new additions blocked.
- Concurrent AI replies overshoot by a few (D8).
- Timezone: period boundaries Asia/Dubai, stored UTC.

## Security

- Plan endpoint scoped by membership + `settings.manage`.
- Plans/subscriptions written only by migrations/seed and platform admin (change 14).
- Usage events never editable via API.

## Manual steps

1. PM fills entitlement values for `standard` (and confirms trial values) before seed migration.

## AI-assistant steps

1. Read design, 0004.
2. Tests first: check/require/record/expiry/period scenarios.
3. Migration + seed (trial, standard). Service. Hook signup to create subscription.
4. Register counter for `seats.max` (members active + pending invites); identity invite calls `require`.
5. Plan page + banners.

## Cross-spec assumptions

- `identity-and-access`: `POST /workspaces` calls `create_default_subscription`; invite calls `require(wid,"seats.max")`.
- Change 3 channels: `require("channels.<type>.max")` on connect; counter = connected channel_accounts.
- Change 6 agents: `require("ai_replies.monthly")` before AI send; `record_usage("ai_replies")` + token keys after send.
- Change 10 campaigns: `require("campaigns.enabled")`, `require("campaign_messages.monthly", n)` before send; record per sent message.
- Change 5 contacts: counter + `require("contacts.max")` on create/import.
- Change 7 files: counter MB + `require("files.storage_mb", size)` on upload.
- Change 14: changes subscriptions.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| 1 | D1 subscription history | New row per change |
| 2 | D2 default plan | `trial`, 14 days |
| 3 | D3 usage totals | SUM over events |
| 4 | D4 monthly period | Calendar month, Asia/Dubai |
| 5 | D5 expiry | On read, no job |
| 6 | D6 status code | 403 `plan_limit` |
| 7 | D7 humans never blocked | Yes |
| 8 | D8 overshoot | Accepted |
| 9 | Entitlement keys | As table |
| 10 | Trial values | As table |
| 11 | Standard values | OPEN |
| 12 | Expiry-blocked features | AI, campaigns, new channels |
| 13 | Banner audience | Owner only |
| 14 | Warning lead time | 7 days |
| 15 | Pending invites count as seats | Yes |
| 16 | Upgrade contact | OPEN |
