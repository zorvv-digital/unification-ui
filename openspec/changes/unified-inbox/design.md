# Design: unified-inbox

> Docs: [Unified inbox](../../../docs/product/features/unified-inbox.md) · [Roles](../../../docs/product/roles.md) · [Handover](../../../docs/product/features/handover.md) · [Compliance](../../../docs/integrations/meta/compliance.md) · [setup-foundation](../setup-foundation/design.md) · [identity-and-access](../identity-and-access/design.md)

`[CONFIRMED]` = PM decided. `[PROPOSED]` = awaiting PM; all in Values to confirm.

## Decisions

- `[CONFIRMED]` WA + IG + Messenger in one inbox; chat look matches each platform.
- `[CONFIRMED]` One assignee per chat; no visibility restriction except R1.
- `[CONFIRMED]` Chat AI switch: assignee or admin; unassigned → claim first.
- `[CONFIRMED]` Handover marker + reason in list; AI not switched off by handover.
- `[CONFIRMED]` Quick replies v1. R1–R4 apply here.
- `[CONFIRMED]` Meta: REST send, webhooks in. SSE to browser. Phone never a key.
- `[PROPOSED]` D1: business-scoped paths `/api/v1/workspaces/{wid}/...`; membership check → `404` if not member.
- `[PROPOSED]` D2: one conversation per (contact channel identity, channel account), forever. No open/closed sessions.
- `[PROPOSED]` D3: v1 message types in: text, image, video, audio, document, sticker, location, reaction, unsupported (placeholder). Out: text + image + document.
- `[PROPOSED]` D4: media downloaded at receive time by a job (Meta URLs expire) into a `Storage` port; adapter = Supabase Storage (S3-compatible).
- `[PROPOSED]` D5: unread is per user (`conversation_reads`).
- `[PROPOSED]` D6: replying to an unassigned chat auto-claims it.
- `[PROPOSED]` D7: quick replies: business-wide, admin manages; no personal ones in v1.
- `[PROPOSED]` D8: WA window closed → composer shows "Send template" (approved templates from `campaigns`), sent as a normal outbound message.
- `[PROPOSED]` D9: IG/Messenger window closed → composer disabled. No `HUMAN_AGENT` tag in v1.
- `[PROPOSED]` D10: Coexistence echoes (messages sent from the WA Business app) shown as outbound, `sender_type=phone_app`.
- `[PROPOSED]` D11: opening a chat does NOT send read receipts (blue ticks) to the customer.
- `[PROPOSED]` D12: search = Postgres `ILIKE` on contact name + `pg_trgm` index on message text.

## Data model

```
conversations   id uuid PK · workspace_id FK · channel_account_id FK (meta-channel-connection)
                · contact_id FK (contacts) · channel text ('whatsapp'|'instagram'|'messenger')
                · assigned_to uuid FK users NULL · assigned_at NULL
                · ai_enabled bool default true
                · last_message_at · last_message_preview text(120)
                · last_inbound_at NULL · window_expires_at NULL
                · created_at · updated_at
                UNIQUE(channel_account_id, contact_id)
                IDX(workspace_id, last_message_at DESC)
messages        id uuid PK · workspace_id · conversation_id FK · channel_account_id (denormalised)
                · direction ('in'|'out') · sender_type ('contact'|'user'|'ai'|'phone_app'|'system')
                · sender_user_id NULL · type text · text NULL · payload jsonb (location, reaction, template vars…)
                · external_id text NULL · status ('received'|'queued'|'sent'|'delivered'|'read'|'failed')
                · error_code NULL · error_message NULL · reply_to_message_id NULL
                · sent_at (customer/Meta time) · created_at
                UNIQUE(channel_account_id, external_id)
                IDX(conversation_id, sent_at DESC)
attachments     id · workspace_id · message_id FK · mime · size_bytes · filename NULL
                · storage_key NULL · meta_media_id NULL · status ('pending'|'stored'|'failed')
conversation_reads  conversation_id · user_id · last_read_at · PK(conversation_id, user_id)
quick_replies   id · workspace_id · title(1–60) · body(1–1000) · shortcut(a-z0-9_-, ≤20) NULL
                · created_by · created_at · updated_at · UNIQUE(workspace_id, shortcut)
```
- Handover state: read from `ai-agent-runtime` (assumed `conversations.handover jsonb` or own table; see cross-spec).
- `messages.channel_account_id` denormalised for the dedupe unique index.

## API endpoints

Base `/api/v1/workspaces/{wid}`. Bearer auth. Errors `{"error","message","fields?"}`.

### `GET /conversations`
Query: `channel`, `assigned=me|unassigned|<uid>`, `handover=true`, `unread=true`, `q`, `cursor`, `limit` (≤100, default 50).
```json
{ "items": [{
    "id": "c1", "channel": "whatsapp",
    "channel_account": {"id": "ca1", "name": "Al Noor Main"},
    "contact": {"id": "k1", "name": "Ahmed", "phone": "+9715…", "username": null, "avatar_url": null},
    "last_message": {"text": "Price?", "type": "text", "direction": "in", "at": "2026-12-21T10:00:00Z"},
    "unread_count": 2, "assigned_to": {"id": "u2", "name": "Libin"},
    "ai_enabled": true, "window_open": true, "window_expires_at": "2026-12-22T10:00:00Z",
    "handover": {"reason": "Wants bulk price", "at": "2026-12-21T09:58:00Z"}
  }],
  "next_cursor": "eyJ0IjoiMjAyNi0xMi0yMVQxMDowMDowMFoiLCJpZCI6ImMxIn0" }
```
- Cursor = base64 `(last_message_at, id)`. R4 off → `phone: null`. R1 off → `created_at >= membership.created_at`.

### `GET /conversations/{cid}`
Same item + `contact` detail. Side effect: none (read is separate).

### `POST /conversations/{cid}/read` → `204`. Upsert `conversation_reads.last_read_at = now()`.

### `GET /conversations/{cid}/messages?before=<cursor>&limit=50`
```json
{ "items": [{
    "id": "m1", "direction": "in", "sender_type": "contact", "sender_user": null,
    "type": "image", "text": "this one?", "status": "received",
    "attachments": [{"id": "a1", "mime": "image/jpeg", "size_bytes": 81234, "url": "https://…signed", "status": "stored"}],
    "reply_to_message_id": null, "sent_at": "2026-12-21T10:00:00Z"
  }], "next_cursor": null }
```
- Oldest-last order reversed by client. `url` = signed URL, 15 min.

### `POST /conversations/{cid}/messages`
```json
// text
{ "type": "text", "text": "Yes, in stock", "client_id": "tmp-123" }
// media (after upload)
{ "type": "image", "attachment_upload_id": "up1", "text": "caption" }
// WA template (D8)
{ "type": "template", "template_id": "t1", "variables": {"1": "Ahmed"} }
// 202
{ "id": "m9", "status": "queued", "client_id": "tmp-123" }
```
Logic: membership → R2 → auto-claim if unassigned (D6) → window check (template exempt) → insert `queued` → enqueue `send_message` → SSE `message.created`.

### `POST /uploads` (multipart, ≤16 MB) → `{"upload_id": "up1", "mime": "image/png", "size_bytes": 1234}` `[PROPOSED]`

### Assignment / AI
| Method | Path | Body | Who | Errors |
|---|---|---|---|---|
| POST | `/conversations/{cid}/claim` | – | any member | 409 `already_assigned` |
| PUT | `/conversations/{cid}/assignee` | `{"user_id"}` | admin, R3 | 403, 422 `not_member` |
| DELETE | `/conversations/{cid}/assignee` | – | assignee, admin | 403 |
| PUT | `/conversations/{cid}/ai` | `{"enabled": false}` | assignee, admin | 409 `claim_required`, 403 |

Claim = `UPDATE … SET assigned_to=:me WHERE id=:cid AND assigned_to IS NULL` (row count 0 → 409).

### Quick replies
| Method | Path | Who |
|---|---|---|
| GET | `/quick-replies?q=` | member |
| POST | `/quick-replies` `{"title","body","shortcut?"}` | admin |
| PATCH/DELETE | `/quick-replies/{id}` | admin |

### Error codes
| Status | `error` |
|---|---|
| 403 | `permission_denied` |
| 404 | `not_found` (also non-member, R1-hidden) |
| 409 | `window_closed`, `already_assigned`, `claim_required`, `shortcut_taken`, `channel_disconnected` |
| 413 | `file_too_large` |
| 422 | `validation_error`, `unsupported_media_type` |

## SSE events (on `/events`)
```json
{ "type": "message.created", "conversation_id": "c1", "message_id": "m1" }
{ "type": "message.updated", "conversation_id": "c1", "message_id": "m1", "status": "read" }
{ "type": "conversation.updated", "conversation_id": "c1" }
{ "type": "conversation.assigned", "conversation_id": "c1", "assigned_to": "u2" }
{ "type": "conversation.handover", "conversation_id": "c1" }
```
- Small events (ids only, setup-foundation D12); client refetches the item. Filter per recipient for R1.

## Screens and states

`/inbox` 3 columns (mobile: stacked):
1. **List**: filter tabs All · Mine · Unassigned · Handed over; channel chips; search. Row: channel icon, name, preview, time, unread badge, assignee avatar, red "Handed over" chip + reason on hover/second line, AI-off icon.
2. **Chat**: platform-styled bubbles (WA green/beige, IG gradient, Messenger blue), status ticks, AI messages labelled "AI", phone-app echoes labelled "Phone". Header: contact, channel account, assign menu, AI switch, claim button. Composer: text, attach, `/` quick replies; window-closed banner (WA: "Send template"; IG/FB: disabled).
3. **Contact panel**: name, phone (R4), channel, tags (from `tagging`), handover reason.
- States: empty inbox ("Connect a channel" CTA), loading skeletons, send failed (retry), disconnected channel banner, Reconnecting badge.
- `/settings/quick-replies`: table + create/edit dialog (admin).

## Background jobs

| Job | Trigger | Does | Retry |
|---|---|---|---|
| `process_inbound_event` | enqueued by `meta-channel-connection` per stored webhook event | parse → contact → conversation → message/status; update window; SSE; then hands message to `ai-agent-runtime` | 3 |
| `download_media` | new attachment | GET Meta media → Storage → `stored` | 3, then `failed` |
| `send_message` | outbound queued | call channel adapter send; save `external_id`, `sent` | 3 (not on 4xx policy errors) |

## Errors and edge cases

- Duplicate webhook → unique `(channel_account_id, external_id)` → ignore.
- Status for unknown message → log + drop.
- Customer edits/deletes message (IG/FB) → update `payload.edited`/`deleted`; show "deleted".
- Channel disconnected → send `409 channel_disconnected`; banner.
- Contact without phone (BSUID) → show username/BSUID label.
- Window expiring during typing → server is source of truth (409).
- Meta rate limit (130429) → retry with backoff.
- Media > Meta limits → `413` before upload.

## Security

- Every query filtered by `workspace_id` from the membership check.
- R1/R4 enforced in the query layer + SSE filter, not only UI.
- Signed media URLs, 15 min. Uploads type-checked by content sniffing.
- Message text never logged.

## Manual steps

- Send real test messages from personal WA/IG/FB accounts to the connected test assets.
- Check each platform's chat look against real app screenshots.
- Create Supabase Storage bucket `media` (private).

## AI-assistant steps

- Write scenario tests first from specs; fixtures for each webhook payload type (save real samples under `apps/api/tests/fixtures/meta/`).
- Generate API types after endpoints; build UI from shadcn components.
- Keep channel-specific send logic in adapters (`meta-channel-connection`); inbox calls the port only.

## Cross-spec assumptions

- `meta-channel-connection`: `channel_accounts` table; stored webhook events; enqueues `process_inbound_event`; `ChannelSender` port with `send(channel_account, recipient, message)`.
- `contacts`: `get_or_create_contact(workspace, channel_account, external_user_id, profile)` returns contact; `contacts.phone` nullable.
- `ai-agent-runtime`: owns handover state (reason, at) readable per conversation; consumes new inbound messages; writes AI messages with `sender_type=ai` via inbox service; owns account/platform AI switches.
- `campaigns`: approved WA templates list + render for D8.
- `identity-and-access`: `memberships` with role + rules R1–R9 + `created_at`.
- `tagging`: tags shown in the contact panel.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| 1 | Paths | `/api/v1/workspaces/{wid}/...` |
| 2 | Conversation model | one per contact per channel account, forever |
| 3 | Inbound types | text, image, video, audio, document, sticker, location, reaction |
| 4 | Outbound types | text, image, document (+ WA template) |
| 5 | Media storage | Supabase Storage via `Storage` port |
| 6 | Upload limit | 16 MB |
| 7 | Unread | per user |
| 8 | Reply to unassigned | auto-claim |
| 9 | Quick replies | business-wide, admin-managed |
| 10 | WA closed window | template send from inbox |
| 11 | IG/FB closed window | disabled; no HUMAN_AGENT tag |
| 12 | Coexistence echoes | shown as "Phone" outbound |
| 13 | Read receipts to customer | not sent |
| 14 | Search | ILIKE + pg_trgm |
| 15 | Page sizes | list 50 (max 100), messages 50 |
| 16 | Signed URL TTL | 15 min |
| 17 | Preview length | 120 chars |
| 18 | Retries | 3 |
