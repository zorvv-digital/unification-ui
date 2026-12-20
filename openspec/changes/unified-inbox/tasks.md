# Tasks: unified-inbox

Owner **TBD** (assigned later). Format: `owner · hours · depends · tests first`.

## 1. Database

- [ ] 1.1 Migration: `conversations`, `messages`, `attachments`, `conversation_reads`, `quick_replies` + indexes, `pg_trgm`. — TBD · 2h · identity-and-access 2.1, meta-channel-connection (channel_accounts), contacts (contacts) · migration test (uniques, indexes)

## 2. Inbound

- [ ] 2.1 `process_inbound_event` for WA text: contact → conversation → message; window; dedupe. Scenarios: First message, Duplicate webhook. — TBD · 3h · 1.1 · 2 scenario tests with saved fixtures
- [ ] 2.2 Parse IG + Messenger text, echoes (`phone_app`), edits/deletes, reactions, location, unsupported. — TBD · 3h · 2.1 · fixture test per type
- [ ] 2.3 Status webhooks, forward-only. Scenario: Out-of-order status. — TBD · 2h · 2.1 · status order test
- [ ] 2.4 `Storage` port + Supabase adapter + fake; `download_media` job. Scenario: Media. — TBD · 3h · 2.1 · job test with fake storage + mocked Meta

## 3. Read API

- [ ] 3.1 `GET /conversations` + cursor + filters. Scenarios: Mixed channels, Pagination, Handed over only, Unassigned. — TBD · 3h · 2.1 · 4 scenario tests
- [ ] 3.2 Search `q` (ILIKE + trigram). — TBD · 1h · 3.1 · search test
- [ ] 3.3 R1 + R4 in query layer. Scenarios: R1 off, R4 off. — TBD · 2h · 3.1 · 2 tests
- [ ] 3.4 Detail, messages list (signed URLs), `POST /read`. Scenario: Per-user unread. — TBD · 3h · 3.1, 2.4 · unread test
- [ ] 3.5 Isolation scenarios for all inbox endpoints. — TBD · 1h · 3.4 · isolation tests

## 4. Send

- [ ] 4.1 `POST /messages` text: R2, window, auto-claim, queue. Scenarios: Text reply inside window, R2 off, WhatsApp window closed, Instagram window closed. — TBD · 3h · 3.4, meta-channel-connection (ChannelSender) · 4 tests
- [ ] 4.2 `send_message` job + failure handling. Scenario: Send fails. — TBD · 2h · 4.1 · job tests with fake sender
- [ ] 4.3 `POST /uploads` + image/document send. — TBD · 3h · 4.1, 2.4 · size/type tests
- [ ] 4.4 WA template send from inbox (D8). — TBD · 2h · 4.1, campaigns (templates) · template-in-closed-window test

## 5. Assignment + AI switch

- [ ] 5.1 Claim / assign / unassign. Scenarios: Claim unassigned, Already assigned, Race, R3 off, Non-member assignee, Assignee releases, Cross-business claim. — TBD · 3h · 3.1 · 7 tests
- [ ] 5.2 `PUT /ai`. Scenarios: Unassigned chat, Not assignee, Admin. — TBD · 2h · 5.1 · 3 tests

## 6. Quick replies

- [ ] 6.1 CRUD API. Scenarios: Create, Duplicate shortcut, Salesperson edits, Other business. — TBD · 2h · 1.1 · 4 tests

## 7. Live updates

- [ ] 7.1 Publish inbox events; R1 filter in SSE fan-out. Scenarios: R1 off, Other business. — TBD · 2h · setup-foundation (realtime), 2.1 · 2 tests

## 8. Web

- [ ] 8.1 `/inbox` layout, list with tabs/chips/search, infinite scroll, handover chip. — TBD · 4h · 3.1 · Vitest list render + filter tests
- [ ] 8.2 Chat view: platform-styled bubbles, ticks, AI/Phone labels, attachments, load older. — TBD · 4h · 3.4 · Vitest bubble variants
- [ ] 8.3 Composer: send, optimistic `client_id`, failed retry, window-closed banner, template picker. — TBD · 3h · 4.1, 4.4 · Vitest composer states
- [ ] 8.4 Header actions: claim, assign menu, AI switch (disabled states by rule). — TBD · 2h · 5.2 · Vitest permission states
- [ ] 8.5 `/` quick-reply picker + `/settings/quick-replies`. — TBD · 3h · 6.1 · Vitest insert test
- [ ] 8.6 SSE wiring: refetch on events; Status tick + New inbound message scenarios. — TBD · 2h · 7.1, 8.2 · Playwright: inbound appears ≤2s
- [ ] 8.7 Mobile layout + empty/loading/disconnected states. — TBD · 2h · 8.1–8.4 · Playwright mobile viewport

## 9. Manual

- [ ] 9.1 Real-device test on WA, IG, Messenger test assets; save payload samples as fixtures. — TBD · 2h · 4.2 · manual checklist
