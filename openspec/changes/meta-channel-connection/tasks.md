# Tasks: meta-channel-connection

Owner **TBD** (assigned later). Format: `owner · hours · depends · tests first`.

## 1. Meta app setup (manual)

- [ ] 1.1 Manual steps 1–9 in design.md with Verde; env values in `.env`; permission list checked. — TBD · 3h · none · manual checklist
- [ ] 1.2 Test assets (test WABA/number, FB Page, IG account) + tunnel (step 10–11). — TBD · 2h · 1.1 · manual

## 2. Database

- [x] 2.1 Migration: `channel_accounts`, `meta_connect_sessions`, `webhook_events` + indexes. — TBD · 2h · identity-and-access 2.1 · migration test (partial unique on type+external_id)

## 3. Meta adapter core

- [x] 3.1 `adapters/meta/client.py`: httpx client, version from env, retries (2 on 5xx/timeout), error mapping (190→TokenInvalid etc.), token redaction in logs. — TBD · 3h · 2.1 · respx tests per error code
- [x] 3.2 Token crypto helper (Fernet). — TBD · 1h · none · encrypt/decrypt + wrong-key test
- [x] 3.3 `signature.py`: `X-Hub-Signature-256` verify + `parse_signed_request` (deauthorize callback). — TBD · 1h · none · valid/invalid/missing tests

## 4. Webhooks

- [x] 4.1 `GET/POST /webhooks/meta`: handshake, signature, store (dedupe), enqueue. Scenarios: Match, Wrong token, Bad signature, Stored, Duplicate delivery. — TBD · 3h · 2.1, 3.3 · 5 scenario tests
- [x] 4.2 Normaliser WA (`messages`, `statuses`, echoes, history) → `InboundMessage`. — TBD · 3h · 4.1 · fixture tests per message type
- [x] 4.3 Normaliser IG + Messenger (`message`, echo, delivery, read, postback, reaction). — TBD · 3h · 4.1 · fixture tests
- [x] 4.4 `meta.process_webhook_event` job: route to account, call contacts/inbox (fakes until ready), unknown account, retries + error kept. Scenarios: Unknown account, Two businesses, Handler crash. — TBD · 3h · 4.2, 4.3 · 3 scenario tests + isolation
- [x] 4.5 `account_update` / quality events → channel fields, lost and reconnected, alert, realtime `channel.updated`. — TBD · 3h · 4.4, 8.3 · Phone app not used, Back again + fixture tests
- [x] 4.6 Replay CLI `uv run python -m app.adapters.meta.replay <event_id|--failed>`. — TBD · 1h · 4.4 · test replays failed row

## 5. Connect WhatsApp

- [x] 5.1 `GET /channels/meta/config` + `POST /channels/whatsapp/connect` (exchange, fetch number, D6, subscribe, register, insert/reuse). Includes webhook check. Scenarios: Connected, Expired code, Already used, No R9, Subscription missing once, Still missing. — TBD · 4h · 3.1, 3.2 · 4 scenario tests (respx)
- [x] 5.2 Coexistence path + `meta.coexistence_sync` job + `history_import_status` updates. Scenario: Coexistence, History import, Not shared. — TBD · 3h · 5.1, 4.4 · 2 scenario tests

## 6. Connect Instagram

- [x] 6.1 `start` + `callback` (state session, short→long token, me, subscribe, redirect). Scenarios: Connected, Bad state. — TBD · 3h · 3.1, 3.2 · 2 scenario tests
- [x] 6.2 `meta.refresh_instagram_tokens` daily job. Scenario: IG refresh. — TBD · 2h · 6.1 · 1 test

## 7. Connect Messenger

- [x] 7.1 `POST /channels/messenger/pages` + `/connect`. Scenarios: Pick page, No pages. — TBD · 3h · 3.1, 3.2 · 2 scenario tests

## 8. Manage channels

- [x] 8.1 `GET /channels`, `DELETE /channels/{id}` (unsubscribe, wipe token, reuse on reconnect), deauthorize callback, `needs_reauth` on 190. Scenarios: List, Disconnect, Reconnect, Revoked, Other business channel. — TBD · 3h · 5.1 · 5 scenario tests
- [x] 8.2 Cleanup jobs (webhook events 30 d, sessions hourly). — TBD · 1h · 4.1 · 2 tests
- [x] 8.3 Webhook check helper + `meta.check_channels` daily job. — TBD · 2h · 3.1, 2.1 · Token stopped silently, subscription restored

## 9. Sending (Channel port)

- [x] 9.1 `ports/channel.py` + Meta adapter `send` (WA text/media/template, IG/Messenger text/media), `mark_read`, `get_media`; fake adapter. Scenarios: all in channels/sending. — TBD · 4h · 3.1 · 7 scenario tests

## 10. Web

- [ ] 10.1 FB JS SDK loader + `/w/{wid}/settings/channels` page (states, reminders, R9 read-only). — TBD · 3h · 5.1 · Vitest card states
- [ ] 10.2 WhatsApp modal (Coexistence question) + Embedded Signup message listener → connect API; history progress via realtime. — TBD · 3h · 10.1, 5.2 · Vitest listener parse
- [ ] 10.3 Instagram redirect + result toast; Messenger popup + page picker. — TBD · 3h · 10.1, 6.1, 7.1 · Vitest picker
- [ ] 10.4 Disconnect dialog + `needs_reauth` banner (channels page + inbox top). — TBD · 2h · 8.1 · Vitest + 1 Playwright happy path (mocked API)

## 11. Data deletion

- [ ] 11.1 Public `/data-deletion` page. — TBD · 1h · none · Open without login
- [ ] 11.2 Delete-customer script with confirm. — TBD · 3h · contacts 1.2, unified-inbox 1.1 · Deleted, Not confirmed

## 12. End-to-end (manual)

- [ ] 12.1 Connect real test WA (normal: Meta test number; Coexistence: UAE number from Seven Sky), IG, Page; send messages from phones; verify events + hand-off logs; save anonymised fixtures. — TBD · 3h · all · manual checklist
