# Design: meta-channel-connection

> Docs: [Meta](../../../docs/integrations/meta/README.md) · [Compliance](../../../docs/integrations/meta/compliance.md) · [Research](../../../docs/research/meta-platform.md) · [Roles](../../../docs/product/roles.md) · [setup-foundation](../setup-foundation/design.md) · [identity-and-access](../identity-and-access/design.md)

`[CONFIRMED]` = PM (2026-12-21). Where Meta defines how something works we follow Meta's standard/recommended way → `[CONFIRMED]`. `[PROPOSED]` = our own internal detail Meta doesn't define (see Values to confirm). Meta facts: recheck against Meta docs at build time.

## Decisions

- `[CONFIRMED]` Channels: WhatsApp, Instagram, Messenger. Verde app (Tech Provider) approved; assume main permissions granted.
- `[CONFIRMED]` WhatsApp via Meta Embedded Signup popup (**v5**, latest, released 2026-10-20; v2/v3 deprecated 2026-10-15). Coexistence required in v1: business keeps using its WA Business phone app with ours; 6 months of chats + contacts imported once after connect.
- `[CONFIRMED]` Instagram: Business Login for Instagram (no Page needed). Messenger: Facebook Login for Business → pick Page. Both as Meta recommends.
- `[CONFIRMED]` Receive by Meta webhooks; send by Meta send APIs (WhatsApp Cloud API, Instagram/Messenger Send API). Not WebSocket.
- `[CONFIRMED]` Phone never a key (BSUID). Tokens encrypted; secrets never in git.
- `[CONFIRMED]` Connect/disconnect: admin, or salesperson with R9.
- `[CONFIRMED]` D1: one webhook URL `/webhooks/meta` for all objects (`whatsapp_business_account`, `instagram`, `page`).
- `[CONFIRMED]` D2: signature check → store raw → `200` → process in background job (never inline). Meta's way.
- `[CONFIRMED]` D3: tokens encrypted at rest (Fernet); key from env (name: Values to confirm).
- `[CONFIRMED]` D4: Graph version from env `META_GRAPH_VERSION`, default `v27.0` (used in Meta's docs, 2026-12-24).
- `[CONFIRMED]` D5: a business can connect any number of WA numbers / IG accounts / Pages. No cap.
- `[CONFIRMED]` D6: an account connected to one business can never be connected to another → `409 channel_in_use`.
- `[CONFIRMED]` D7: disconnect keeps old chats visible, read-only; reconnect reuses the same row.
- `[CONFIRMED]` (2026-12-24) D9: Channels page shows Connected / Connection lost / Not connected. Connected only after the webhook check. Why: other developers had connections that looked fine but received nothing.
- `[CONFIRMED]` (2026-12-24) D10: data deletion = public page with instructions; we delete by hand. Why: Meta accepts it; simplest.
- `[CONFIRMED]` D8: Coexistence contacts + history sync starts automatically right after connect (once).

## Data model

Columns `[PROPOSED]`.

```
channel_accounts
  id uuid PK · workspace_id FK CASCADE
  type text ('whatsapp'|'instagram'|'messenger')
  external_id text            -- WA phone_number_id | IG account id | Page id
  display_name text           -- WA verified name | IG @username | Page name
  handle text NULL            -- WA display phone "+971 50 123 4567" | IG username
  waba_id text NULL · business_id text NULL (Meta portfolio)
  meta_person_id text NULL    -- IG, Messenger: who allowed it; the deauthorize callback names only them
  token_encrypted bytea NULL · token_expires_at timestamptz NULL (IG only) · pin_encrypted bytea NULL (WA)
  status text ('connected'|'needs_reauth'|'disconnected')
  lost_reason text NULL · lost_at timestamptz NULL      -- set with needs_reauth
  coexistence bool default false
  history_import_status text ('none'|'pending'|'running'|'done'|'not_shared'|'failed') default 'none'
  quality_rating text NULL · messaging_limit_tier text NULL (WA, from account_update)
  connected_by FK users · connected_at · disconnected_at NULL · created_at · updated_at
  UNIQUE(type, external_id) WHERE status <> 'disconnected'
  INDEX(workspace_id)

meta_connect_sessions         -- short-lived OAuth state (IG) / page selection (Messenger)
  id uuid PK · workspace_id · user_id · kind ('instagram'|'messenger')
  state text UNIQUE · payload_encrypted bytea NULL (user token for page pick)
  expires_at (now+10 min) · created_at

webhook_events
  id uuid PK · object text · body_sha256 text UNIQUE · payload jsonb
  received_at · processed_at NULL · attempts int · error text NULL
  INDEX(processed_at) WHERE processed_at IS NULL
```
- No `workspace_id` on `webhook_events` (one payload may hold several businesses). Resolved per entry in processing.
- Retention `[PROPOSED]`: delete processed `webhook_events` after 30 days (daily job). Value to confirm.

## API endpoints

Connect flows `[CONFIRMED]` (Meta's way); our paths/JSON shapes are internal.

Base `/api/v1/workspaces/{wid}` (identity-and-access rule: not a member → `404`). Exceptions without `{wid}`: Instagram callback, Meta webhooks.

### `GET /api/v1/workspaces/{wid}/channels/meta/config`
```json
{ "app_id": "123", "graph_version": "v27.0", "wa_config_id": "456", "fb_login_config_id": "789" }
```

### `POST /api/v1/workspaces/{wid}/channels/whatsapp/connect`
Web: `FB.login(cb, {config_id, response_type:"code", override_default_response_type:true, extras:{version:"v5"}})`.
- v5: phone-app signup (Coexistence) is on by default; no `featureType`, no `sessionInfoVersion`. "New number" → `extras:{version:"v5", features:[{name:"whatsapp_business_app_onboarding", enabled:false}]}`.
- `code` from the callback: valid 5 minutes → post at once.
- `message` event from `facebook.com`, `type:"WA_EMBEDDED_SIGNUP"`: `FINISH` = new number; `FINISH_WHATSAPP_BUSINESS_APP_ONBOARDING` = Coexistence → `coexistence:true`; `CANCEL` → back to idle; `ERROR` → show `error_message`.
- Coexistence event may carry only `waba_id` → `phone_number_id` optional in our request; server reads `GET /{v}/{waba_id}/phone_numbers`; more than one → use the one with `is_on_biz_app: true` not yet connected.
```json
// req
{ "code": "AQB…", "waba_id": "1023…", "phone_number_id": "1099…", "coexistence": true }
// 201
{ "id": "c1…", "type": "whatsapp", "display_name": "Al Noor Mobiles", "handle": "+971 50 123 4567",
  "status": "connected", "coexistence": true, "history_import_status": "pending", "connected_at": "2026-12-21T10:00:00Z" }
```
Server steps:
1. `GET /{v}/oauth/access_token?client_id&client_secret&code` → business token.
2. `GET /{v}/{phone_number_id}?fields=display_phone_number,verified_name,quality_rating`.
3. Check D6 (`409`).
4. `POST /{v}/{waba_id}/subscribed_apps`, then **webhook check**: `GET` the same path must list our app; missing → subscribe once more, still missing → `502 webhook_not_ready`, not connected.
5. Non-Coexistence: `POST /{v}/{phone_number_id}/register {"messaging_product":"whatsapp","pin":"<6 digits>"}`. PIN `[PROPOSED]`: random 6 digits, stored encrypted in `channel_accounts.pin_encrypted bytea NULL` (needed if the number is re-registered).
6. Insert/reuse row (D7). Encrypt token.
7. Coexistence: enqueue `meta.coexistence_sync(channel_id)` → `POST /{v}/{phone_number_id}/smb_app_data {"messaging_product":"whatsapp","sync_type":"smb_app_state_sync"}` then `{"sync_type":"history"}`. Within 24 h of onboarding; each only once; otherwise the business must disconnect and connect again (Meta). History webhook error `2593109` = business didn't share history → `not_shared`.
8. Publish realtime `channel.updated`.

### Instagram
- `GET /api/v1/workspaces/{wid}/channels/instagram/start` → `200 {"url"}` `[PROPOSED]`, and the web app opens it. Why not `302`: a browser that opens an address can't send the login. The url: `https://www.instagram.com/oauth/authorize?client_id&redirect_uri&response_type=code&scope=instagram_business_basic,instagram_business_manage_messages&state=<session.state>`
- `GET /api/v1/channels/instagram/callback?code&state` (no Bearer; auth via `state` → session):
  1. `POST https://api.instagram.com/oauth/access_token` → short token + `user_id`.
  2. `GET https://graph.instagram.com/access_token?grant_type=ig_exchange_token` → long token (60 days).
  3. `GET graph.instagram.com/{v}/me?fields=user_id,username,name`.
  4. D6 check; insert row; `POST graph.instagram.com/{v}/me/subscribed_apps?subscribed_fields=messages,messaging_postbacks,messaging_seen,message_reactions`; webhook check with `GET` on the same path.
  5. `302 {WEB_URL}/w/{wid}/settings/channels?connected=instagram` (or `?error=<code>`: `session_expired`, `access_denied` = the person said no, or a code of the table below). A `state` that we don't know has no business: `{WEB_URL}/?error=session_expired`.

### Messenger
- Web: `FB.login({config_id: fb_login_config_id, response_type:"code"})`.
- `POST /api/v1/workspaces/{wid}/channels/messenger/pages`
```json
// req
{ "code": "AQC…" }
// 200
{ "session_id": "s1…", "pages": [ { "id": "1122…", "name": "Al Noor Mobiles", "picture_url": "https://…", "in_use": false } ] }
```
  Server: code → user token → long-lived user token → `GET /{v}/me/accounts?fields=id,name,access_token,picture` → store encrypted in `meta_connect_sessions`.
- `POST /api/v1/workspaces/{wid}/channels/messenger/connect`
```json
// req
{ "session_id": "s1…", "page_id": "1122…" }
// 201 → channel object (type "messenger")
```
  Server: page token from session → D6 check → `POST /{v}/{page_id}/subscribed_apps?subscribed_fields=messages,messaging_postbacks,message_echoes,message_deliveries,message_reads` → webhook check (`GET` same path) → insert row → delete session.

### `GET /api/v1/workspaces/{wid}/channels`
```json
{ "items": [ { "id": "c1…", "type": "whatsapp", "display_name": "Al Noor Mobiles", "handle": "+971 50 123 4567",
  "status": "connected", "coexistence": true, "history_import_status": "running",
  "quality_rating": "GREEN", "connected_by": { "id": "u1…", "name": "Sara" }, "connected_at": "…",
  "lost_reason": null, "lost_at": null } ] }
```
- `lost_reason`, `lost_at` `[PROPOSED]`: the page must say why a connection was lost. `primary_inactivity` = the phone app wasn't opened · `token_invalid`, `access_removed`, `partner_removed`, `account_offboarded` = connect again · `banned`, `account_deleted` = Meta closed the account · `webhook_not_ready` = messages can't reach us.
- Disconnected accounts are in the list too. Every connect call answers with this same object.

### `DELETE /api/v1/workspaces/{wid}/channels/{id}` → `204`
1. WA: `DELETE /{waba_id}/subscribed_apps` (only if no other connected number of ours on that WABA). IG/Page: `DELETE …/subscribed_apps`.
2. Meta call fails → still disconnect locally; log warning.
3. `token_encrypted=null`, `status=disconnected`, `disconnected_at=now`.

### Webhooks (no Bearer) `[CONFIRMED]` (Meta's way)
- `GET /webhooks/meta?hub.mode=subscribe&hub.verify_token=…&hub.challenge=…` → challenge / `403`.
- `POST /webhooks/meta` → signature check on raw bytes → insert `webhook_events` (ON CONFLICT body_sha256 DO NOTHING) → enqueue → `200`.
- `POST /webhooks/meta/deauthorize` → parse `signed_request` (HMAC app secret) → user id → mark that user's IG/Page channels `needs_reauth` + reconnect banner. `[CONFIRMED]` (Meta's way)

### Errors
| Status | `error` | When |
|---|---|---|
| 400 | `meta_code_invalid` | code exchange failed/expired |
| 400 | `meta_error` | Meta refused it for another reason; `message` holds Meta's text `[PROPOSED]` |
| 400 | `meta_permission_missing` | Meta says permission not granted (→ checkpoints: tell PM) |
| 403 | `forbidden` | no R9 / not admin |
| 404 | `not_found` | channel not in business |
| 409 | `channel_in_use` | D6 |
| 410 | `session_expired` | connect session gone |
| 502 | `webhook_not_ready` | webhook check failed twice: "Connected to Meta, but messages can't reach us yet. Try again." |
| 502 | `meta_unavailable` | Meta 5xx/timeout after 2 retries |

## Lost connections

| Signal | Result |
|---|---|
| Any Meta call → error 190 | `needs_reauth`, reason `token_invalid` |
| `account_update` `PARTNER_REMOVED` / `ACCOUNT_OFFBOARDED` | `needs_reauth`; reason from `disconnection_info.reason` (e.g. `PRIMARY_INACTIVITY` = phone app not opened) |
| `account_update` `ACCOUNT_RECONNECTED` | webhook check → `connected` |
| Deauthorize callback | `needs_reauth`, reason `access_removed` |
| `meta.check_channels` finds token or subscription missing | subscribe again; fails → `needs_reauth` |

Each change to `needs_reauth`: `channel.updated` + `notify("channel_disconnected")` once. Why the regular check: Messenger tokens can stop without Meta telling us.

## Webhook processing `[CONFIRMED]` (Meta's way)

Job `meta.process_webhook_event(event_id)`: for each `entry[]` → each `changes[]`/`messaging[]` → normaliser → hand-off.

WhatsApp inbound (shape, trimmed):
```json
{ "object": "whatsapp_business_account", "entry": [ { "id": "<WABA_ID>", "changes": [ { "field": "messages", "value": {
  "metadata": { "phone_number_id": "1099…", "display_phone_number": "971501234567" },
  "contacts": [ { "profile": { "name": "Ahmed" }, "wa_id": "971509876543", "user_id": "<BSUID>" } ],
  "messages": [ { "from": "971509876543", "id": "wamid.HBg…", "timestamp": "1766311200", "type": "text", "text": { "body": "Price of iPhone 16?" } } ] } } ] } ] }
```
Instagram / Messenger inbound:
```json
{ "object": "instagram", "entry": [ { "id": "<IG_ACCOUNT_ID>", "time": 1766311200000, "messaging": [
  { "sender": { "id": "<IGSID>" }, "recipient": { "id": "<IG_ACCOUNT_ID>" }, "timestamp": 1766311200000,
    "message": { "mid": "aWdf…", "text": "Do you deliver to Sharjah?" } } ] } ] }
```
(`object: "page"` same shape; sender = PSID.)

Field → action:
| Source | Field / event | Action |
|---|---|---|
| WA | `messages.messages[]` | resolve contact → `ingest_inbound` |
| WA | `messages.statuses[]` | `apply_status` (sent/delivered/read/failed + error) |
| WA | `smb_message_echoes` | `ingest_inbound(direction=outbound, sender_type=business_app)` |
| WA | `history` | `ingest_inbound(is_history=true)` per message; progress → `history_import_status` |
| WA | `smb_app_state_sync` | `contacts.service.upsert_from_phonebook(...)` |
| WA | `account_update`, `phone_number_quality_update` | update `quality_rating` / `messaging_limit_tier`; ban/disable → `needs_reauth` + realtime |
| WA | `message_template_status_update` | `campaigns.service.on_template_status(...)` (campaigns spec) |
| IG/Page | `message` (not echo) | resolve → `ingest_inbound` |
| IG/Page | `message.is_echo` | outbound `sender_type=business_app` (skip if mid already sent by us) |
| IG/Page | `delivery`, `read` | `apply_status` |
| IG/Page | `postback`, `reaction` | `ingest_inbound(type=postback/reaction)` |
| any | unknown field | mark processed, `error=unhandled_field` (no retry) |

Normalised hand-off (Python dataclass):
```
InboundMessage(workspace_id, channel_account_id, channel, contact_id, external_message_id,
  direction 'inbound'|'outbound', sender_type 'customer'|'business_app', type 'text'|'image'|'audio'|'video'|'document'|'sticker'|'location'|'contacts'|'interactive'|'reaction'|'postback'|'unsupported',
  text, media {meta_media_id|url, mime, filename, caption}, reply_to_external_id, sent_at, is_history, raw)
```
- Media: pass Meta media id/URL only; `unified-inbox` downloads (WA media URLs expire ~5 min → download job runs immediately).
- Idempotency: inbox dedupes on `(channel_account_id, external_message_id)`.

## Channel port `[CONFIRMED]`

```
app/ports/channel.py
  Channel.send(account, recipient: Recipient, msg: OutboundMessage) -> SendResult(external_message_id)
  Channel.mark_read(account, external_message_id)            # WA read receipts
  Channel.get_media(account, media_ref) -> bytes, mime
  errors: WindowClosed, RateLimited, TokenInvalid, RecipientInvalid, ChannelUnavailable, MetaError
app/adapters/meta/{client.py, whatsapp.py, instagram.py, messenger.py, normalise.py, signature.py}
app/adapters/meta/fake.py     # records calls; for tests of other modules
```
- WA recipient: as Meta's Cloud API defines (BSUID if present, else `wa_id`) `[CONFIRMED]`; recheck send-by-BSUID at build time.
- Window logic (24 h) lives in `unified-inbox`; adapter only maps Meta's error.

## Background jobs

| Job | Trigger | Does |
|---|---|---|
| `meta.process_webhook_event` | every stored webhook | normalise + hand-off; 3 retries |
| `meta.coexistence_sync` | after Coexistence connect | start contacts + history sync |
| `meta.refresh_instagram_tokens` `[CONFIRMED]` (Meta's way) | daily 03:00 Asia/Dubai `[PROPOSED]` | refresh long-lived tokens expiring ≤7 days `[PROPOSED]` |
| `meta.check_channels` | daily `[PROPOSED]` | token + subscription check of every connected channel |
| `meta.cleanup_webhook_events` | daily 04:00 | delete processed rows >30 days |
| `meta.cleanup_connect_sessions` | hourly | delete expired sessions |

## Screens and states

**`/w/{wid}/settings/channels`** (also embedded as `/onboarding` step 1). Layout: [How a business connects](../../../docs/integrations/meta/how-it-works.md).
- WhatsApp "Connect" → "I use the WhatsApp Business app" (Coexistence) or "New number" → Meta popup.
- WhatsApp Coexistence row: "Open the WhatsApp Business app on your phone at least every 13 days, or Meta ends the connection."
- WhatsApp after connect: "Add a payment card in your Meta account. Meta bills you for messages."
- Instagram after connect: "In the Instagram app, turn on Allow access to messages (Connected tools)." Why: without it no message arrives, and Meta's subscription check doesn't show it.
- Before Coexistence connect, tell them: linked devices must be linked again; broadcast lists become read-only; disappearing messages turn off; group chats stay on the phone only.
- Instagram card: "Connect Instagram" → full redirect.
- Messenger card: "Connect Messenger" → popup → page picker list (radio, `in_use` disabled with "Connected to another business").
- Connected row: icon, name, handle, status chip, "connected by Sara · 21 Dec", "Disconnect" (confirm dialog: "Old chats stay visible. New messages stop.").
- States: Not connected (Connect) · connecting (spinner, buttons disabled) · Connected (Disconnect) · Connection lost (red, "New messages are not coming in.", Reconnect) · error toast in plain words.
- `needs_reauth` in the API = "Connection lost" on screen.
- Coexistence: progress line "Importing chat history (last 6 months)…" → "History imported" / "Old chats were not shared" / "Import failed — contact support".
- No R9: cards read-only, buttons hidden.
- Inbox top banner when any channel `needs_reauth` (admins + R9 users): "Instagram: connection lost. Reconnect".

## Errors and edge cases

- Popup closed / user cancels → no API call; card back to idle.
- Popup blocked → toast "Allow pop-ups".
- WA number already on another BSP/API → Meta error → shown as-is with "Contact support".
- Coexistence sync window (24 h) missed → `history_import_status=failed`; no re-import (Meta allows once).
- Webhook for disconnected channel → ignored (`unknown_account`).
- Webhook burst (history import: thousands) → job queue handles; inbox ingest must skip AI + notifications when `is_history`.
- Echo of a message we sent via API (IG/Page `is_echo` with our mid) → skip (dedupe in inbox).
- Meta retries webhooks for up to days if non-200 → always `200` after store; signature failures `401`.
- Clock: Meta timestamps (WA seconds, IG/Page ms) → UTC.

## Security

- `X-Hub-Signature-256` on every POST; constant-time compare; raw body before JSON parse.
- Instagram webhooks: signed with the Instagram app secret (`INSTAGRAM_APP_SECRET`) as Meta defines `[CONFIRMED]`; recheck at build time.
- Tokens: Fernet-encrypted at rest; never returned by API; never logged (log redaction filter).
- OAuth `state`: random 32 bytes, single use, 10 min.
- Isolation: every channel query filters `workspace_id`; webhook resolution only via `channel_accounts`; test proves A's event never reaches B.
- R9 check on connect/disconnect endpoints.

## Data deletion

- Public page `/data-deletion`, no login: "Email {DATA_DELETION_EMAIL} with your phone number or Instagram name and the business you wrote to. We will delete your chats and details and confirm by email."
- We check the request comes from that person, then run `uv run python -m app.tools.delete_customer --workspace … --contact …` `[PROPOSED]`: shows what will be deleted, asks to confirm, then permanently removes contact, chats, messages, files, tags. Why a script: "Delete contact" in the app only hides it.

## Manual steps (person) `[CONFIRMED]`

Meta setup guide for the developer, following Meta's docs. Do with Verde (app owner) where access is needed.
1. Get from Verde: App ID, App Secret, developer role on the app, list of approved permissions. Check list contains: `whatsapp_business_management`, `whatsapp_business_messaging`, `business_management`, `pages_show_list`, `pages_messaging`, `pages_manage_metadata`, `instagram_business_basic`, `instagram_business_manage_messages`. Missing → tell PM (checkpoints).
2. App Dashboard → add products: WhatsApp, Messenger, Instagram (API with Instagram Login), Facebook Login for Business, Webhooks.
3. Facebook Login for Business → Configurations → create **WhatsApp Embedded Signup** configuration (WhatsApp Embedded Signup login variation; the version is set in code) → copy `config_id` → `META_WA_CONFIG_ID`.
4. Create a second configuration for **Messenger** (permissions: `pages_show_list`, `pages_messaging`, `pages_manage_metadata`, `business_management`) → `META_FB_LOGIN_CONFIG_ID`.
5. Allowed domains for JS SDK + valid OAuth redirect URIs: web origin(s), `{API_URL}/api/v1/channels/instagram/callback`.
6. Instagram product → Business Login settings → redirect URI above → copy Instagram App ID/Secret.
7. Webhooks: callback `{API_URL}/webhooks/meta`, verify token = `META_WEBHOOK_VERIFY_TOKEN` (random string). Subscribe:
   - `whatsapp_business_account`: `messages`, `account_update`, `phone_number_quality_update`, `message_template_status_update`, `history`, `smb_message_echoes`, `smb_app_state_sync`
   - `page`: `messages`, `messaging_postbacks`, `message_echoes`, `message_deliveries`, `message_reads`
   - `instagram`: `messages`, `messaging_postbacks`, `messaging_seen`, `message_reactions`
8. Deauthorize callback URL `{API_URL}/webhooks/meta/deauthorize`; data deletion **instructions URL** `{WEB_URL}/data-deletion`; privacy policy URL. App must be in Live mode.
9. Generate `TOKEN_ENCRYPTION_KEY`: `python -c "from cryptography.fernet import Fernet;print(Fernet.generate_key().decode())"`. Put all values in `.env` (never git).
10. Local webhooks: tunnel (`cloudflared tunnel --url http://localhost:8000`) → set as callback while testing. Meta allows one callback URL per app → only one developer at a time; others use recorded fixtures (`tests/fixtures/meta/*.json`).
11. Test assets: a test WABA + test number (WhatsApp → API Setup), a test FB Page, a test IG professional account linked to a tester role.
12. End-to-end check: connect each channel in the app, send a message from a phone, see `webhook_events` row + inbox hand-off log.

## AI-assistant steps

- Prompt: *"Implement task X.Y of openspec change meta-channel-connection. Read AGENTS.md. Use ponytail + karpathy-guidelines. Test first with fixtures from `tests/fixtures/meta/`; never call real Meta in tests (use `respx`/fake adapter)."*
- Save real webhook payloads (anonymised) as fixtures when first received.

## Cross-spec assumptions

- `contacts.service.resolve_identity(workspace_id, channel_account_id, channel, external_id, wa_id?, phone?, username?, profile_name?) -> contact_id` (contacts change).
- `contacts.service.upsert_from_phonebook(workspace_id, channel_account_id, entries[])` for Coexistence contact sync.
- `inbox.service.ingest_inbound(InboundMessage)` idempotent on `(channel_account_id, external_message_id)`; skips AI/notifications when `is_history` or `sender_type=business_app`.
- `inbox.service.apply_status(channel_account_id, external_message_id, status, error?)`.
- `campaigns.service.on_template_status(...)` consumes template webhooks.
- Workspace dependency + permission check (`require_permission("R9")`) from identity-and-access.
- `platform-ops`: `notify("channel_disconnected")`.

## Values to confirm

Our internal details only (Meta doesn't define them). All else above is `[CONFIRMED]`.

| # | Value | Proposed |
|---|---|---|
| 1 | Token encryption key env name | `TOKEN_ENCRYPTION_KEY` |
| 2 | Register PIN | random 6 digits, stored encrypted on the row |
| 3 | Connect session TTL | 10 min |
| 4 | IG token refresh schedule | daily 03:00 Asia/Dubai, tokens ≤7 days to expiry |
| 5 | Webhook event retention | 30 days |
| 6 | Unknown-account events | ignored, kept 30 days |
| 7 | Data deletion email | open: PM gives the address |
| 8 | Meta call retries | 2 retries on 5xx/timeout |
| 9 | Webhook job retries | 3 |
| 10 | Channel check | daily |
| 11 | Data deletion reply time shown on the page | "within 30 days" |
