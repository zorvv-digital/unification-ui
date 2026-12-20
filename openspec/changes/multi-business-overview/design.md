# Design: multi-business-overview

> Docs: [Multi-business](../../../docs/product/features/multi-business.md) · [Reports](../../../docs/product/features/reports.md) · [setup-foundation](../setup-foundation/design.md) · [identity-and-access](../identity-and-access/design.md)

`[CONFIRMED]` = PM decided. `[PROPOSED]` = awaiting PM; all in Values to confirm.

## Decisions

- `[CONFIRMED]` Overview page, one card per business: unread chats, chats waiting after handover, today's new leads. Read-only. Built after inbox + handover.
- `[CONFIRMED]` Reports v1 = basic counts: leads, conversions, AI replies, handovers.
- `[CONFIRMED]` Cross-feature reads go through the other module's `service.py`, never its tables (setup-foundation rule).
- `[PROPOSED]` V1: counts are business-wide (same for every member), not per user.
- `[PROPOSED]` V2: `/overview` shown in nav only when user has ≥2 businesses; with 1 → hidden.
- `[PROPOSED]` V3: reports visible to owner/admin only (sales `403`).
- `[PROPOSED]` V4: "lead" = new contact whose first inbound message falls in range.
- `[PROPOSED]` V5: "conversion" = conversation marked converted (`conversations.converted_at`, set by a human in the inbox).
- `[PROPOSED]` V6: "AI reply" = outbound message with `sender_type='ai'`.
- `[PROPOSED]` V7: "handover" = handover event (each handover counts, even repeats on same chat).
- `[PROPOSED]` V8: "unread chat" = conversation with `unread_count > 0` at business level (not per user).
- `[PROPOSED]` V9: "handover waiting" = conversation with active handover and no human reply since.
- `[PROPOSED]` V10: overview refresh = refetch on window focus + every 60 s; no SSE.
- `[PROPOSED]` V11: report ranges: Today, 7 days (default), 30 days, custom; max 366 days.
- `[PROPOSED]` V12: per-channel breakdown included.
- `[PROPOSED]` V13: no caching; compute per request (low volume).

## Data model

No new tables. Reads via services:

| Count | Source service (owner change) | Function `[PROPOSED]` |
|---|---|---|
| unread_chats | inbox (`unified-inbox`) | `count_unread(workspace_id) -> int` |
| handover_waiting | agents (`ai-agent-runtime`) | `count_handover_waiting(workspace_id) -> int` |
| new_leads_today / leads | contacts (`contacts`) | `count_new_leads(workspace_id, start_utc, end_utc, by_channel) ` |
| conversions | inbox (`unified-inbox`) | `count_conversions(workspace_id, start_utc, end_utc, by_channel)` |
| ai_replies | inbox (`unified-inbox`) | `count_ai_replies(workspace_id, start_utc, end_utc, by_channel)` |
| handovers | agents (`ai-agent-runtime`) | `count_handovers(workspace_id, start_utc, end_utc, by_channel)` |

- Business timezone: `workspaces.timezone` (IANA, default `Asia/Dubai`) `[PROPOSED]`, owned by identity-and-access.
- Day boundaries computed in business tz, converted to UTC before calling services.

## API endpoints

`/api/v1`, JSON, `Authorization: Bearer <token>`.

### `GET /api/v1/overview`
```json
// 200
{ "cards": [
  { "workspace_id": "6f1c…", "name": "Al Noor Mobiles", "role": "owner",
    "unread_chats": 3, "handover_waiting": 1, "new_leads_today": 2,
    "timezone": "Asia/Dubai", "last_used_at": "2026-12-21T09:00:00Z" }
] }
```
- Order: `last_used_at` desc, then name.
- One failing business count → card has `"error": "unavailable"` and null counts; others still returned.

### `GET /api/v1/workspaces/{id}/reports?from=2026-12-15&to=2026-12-21`
```json
// 200
{ "from": "2026-12-15", "to": "2026-12-21", "timezone": "Asia/Dubai",
  "totals": { "leads": 10, "conversions": 2, "ai_replies": 40, "handovers": 3 },
  "by_channel": {
    "whatsapp":  { "leads": 6, "conversions": 2, "ai_replies": 30, "handovers": 2 },
    "instagram": { "leads": 4, "conversions": 0, "ai_replies": 10, "handovers": 1 },
    "messenger": { "leads": 0, "conversions": 0, "ai_replies": 0,  "handovers": 0 } } }
```

Errors:
| Status | `error` | When |
|---|---|---|
| 401 | `unauthorized` | no/invalid token |
| 403 | `forbidden` | member without report access |
| 404 | `not_found` | not a member |
| 422 | `validation_error` | bad dates, from>to, >366 days |

## Screens and states

**`/overview`**
- Grid of cards: name, role, 3 counts (badge style), "Open" on click.
- States: loading skeleton · empty (no memberships → `/signup/business`) · card error ("Couldn't load", retry) · zero counts ("All clear").
- Click → set current business (switcher logic) → `/inbox`. Counts link: unread → inbox filter unread; handover → filter handover.

**`/reports`**
- Range picker (Today / 7d / 30d / Custom). 4 total tiles + per-channel table.
- States: loading · empty (all zeros, "No activity in this range") · 403 page for sales (hidden in nav) · error + retry.

## Background jobs

None.

## Errors and edge cases

- User removed from a business → card disappears next fetch.
- Business with no channels connected → counts 0, card hint "Connect a channel" → `/onboarding`.
- DST: none in Asia/Dubai; logic uses IANA tz anyway.
- Many businesses (>20) → still one request; services called per workspace, `[PROPOSED]` limit 50 cards.

## Security

- `get_current_user` required. Overview lists only caller memberships.
- Reports: membership check → 404; role check → 403.
- Isolation tests: overview with non-member business; reports with other business id.

## Manual steps

- None beyond seeding test data for a demo.

## AI-assistant steps

1. Write scenario tests first (fake services returning fixed counts).
2. Implement `modules/insights/service.py` calling other services; router; schemas.
3. Generate API types; build pages with shadcn Card/Table.
4. Vitest render tests for states.

## Cross-spec assumptions

- `unified-inbox` exposes `count_unread`, `count_conversions`, `count_ai_replies`; has `conversations.converted_at` + `unread_count`, `messages.sender_type`.
- `ai-agent-runtime` exposes `count_handover_waiting`, `count_handovers` (handover events stored).
- `contacts` exposes `count_new_leads` with channel of first message.
- `identity-and-access` provides `workspaces.timezone`, membership/role check, switcher (`last_used_at`).

## Values to confirm

| # | Value | Proposed |
|---|---|---|
| V1 | Counts per business or per user | Business-wide |
| V2 | Overview visibility | Only if ≥2 businesses |
| V3 | Who sees reports | Owner/admin only |
| V4 | Lead definition | New contact, first inbound message in range |
| V5 | Conversion definition | Human marks chat converted |
| V6 | AI reply definition | Outbound msg `sender_type='ai'` |
| V7 | Handover count | Every handover event |
| V8 | Unread definition | Business-level `unread_count>0` |
| V9 | Handover waiting | Active handover, no human reply since |
| V10 | Refresh | Focus + 60 s polling |
| V11 | Ranges | Today/7d/30d/custom, max 366 d |
| V12 | Per-channel breakdown | Yes |
| V13 | Caching | None |
| V14 | Max cards | 50 |
| V15 | `workspaces.timezone` default | Asia/Dubai |
