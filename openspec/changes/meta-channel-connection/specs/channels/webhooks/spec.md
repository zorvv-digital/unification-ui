# Spec Delta

## Purpose

Receive Meta webhooks (WhatsApp, Instagram, Messenger), verify, store, process, hand off.

## ADDED Requirements

### Requirement: Verify handshake
`GET /webhooks/meta` SHALL echo `hub.challenge` when `hub.verify_token` matches.

#### Scenario: Match
- **WHEN** `hub.mode=subscribe`, correct token
- **THEN** `200`, body = challenge

#### Scenario: Wrong token
- **WHEN** token wrong
- **THEN** `403`

### Requirement: Signature check
`POST /webhooks/meta` SHALL verify `X-Hub-Signature-256` (HMAC-SHA256, raw body, app secret) before storing.

#### Scenario: Bad signature
- **WHEN** missing/wrong signature
- **THEN** `401`; nothing stored

### Requirement: Store fast, process async
Valid payload SHALL be stored in `webhook_events` and answered `200` within 2 s; processing runs in job `meta.process_webhook_event`.

#### Scenario: Stored
- **WHEN** valid signed payload
- **THEN** `200`; one `webhook_events` row; job enqueued

#### Scenario: Duplicate delivery
- **WHEN** identical body delivered twice
- **THEN** one row (dedupe on body hash); `200` both times

### Requirement: Route to business
Each entry SHALL resolve to a `channel_accounts` row by external id (phone_number_id / IG account id / Page id).

#### Scenario: Unknown account
- **WHEN** event for an unknown or disconnected account
- **THEN** marked processed with `error=unknown_account`; no hand-off

### Requirement: Hand off inbound messages
Processing SHALL resolve the contact via `contacts.service.resolve_identity` and pass a normalised `InboundMessage` to `inbox.service.ingest_inbound`.

#### Scenario: WhatsApp text
- **WHEN** WA `messages` event with text from a customer
- **THEN** `resolve_identity` called with BSUID/wa_id; `ingest_inbound` called once with `channel=whatsapp`, `text`, `external_message_id`

#### Scenario: Phone-app echo
- **WHEN** `smb_message_echoes` (Coexistence) / IG or Messenger `is_echo`
- **THEN** `ingest_inbound` with `direction=outbound`, `sender_type=business_app`

#### Scenario: History import
- **WHEN** `history` webhook batch
- **THEN** each message ingested with `is_history=true` (no AI, no notification); `history_import_status` updated

#### Scenario: Status update
- **WHEN** WA `statuses` / Messenger `delivery`/`read`
- **THEN** `inbox.service.apply_status(external_message_id, status)` called

### Requirement: Retry and failure
Processing failure SHALL retry (3 attempts, setup-foundation) then keep the row with `error` for replay.

#### Scenario: Handler crash
- **WHEN** hand-off raises 3 times
- **THEN** row `error` set, `processed_at` null; admin replay command can re-run it

### Requirement: Business isolation
An event SHALL only reach the business owning the matched channel.

#### Scenario: Two businesses
- **WHEN** events for A's and B's numbers arrive in one payload
- **THEN** each hand-off carries its own `workspace_id`; none crosses
