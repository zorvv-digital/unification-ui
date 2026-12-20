# Spec Delta

## Purpose

Store inbound messages from Meta webhooks, send manual replies, track statuses, enforce the 24-hour window.

## ADDED Requirements

### Requirement: Inbound message
A stored webhook message event SHALL create or reuse the contact's conversation and insert one message.

#### Scenario: First message
- **WHEN** new WhatsApp user messages a connected number
- **THEN** contact (via `contacts`) + conversation + inbound message created; `window_expires_at` = message time + 24h; SSE `message.created`

#### Scenario: Duplicate webhook
- **WHEN** Meta delivers the same message id twice
- **THEN** one message row

#### Scenario: Media
- **WHEN** inbound image
- **THEN** message type `image`; media downloaded to storage by a job; attachment has `storage_key`, `mime`, `size`

### Requirement: Manual reply
`POST /api/v1/workspaces/{wid}/conversations/{cid}/messages` SHALL queue a send via the Meta REST API.

#### Scenario: Text reply inside window
- **WHEN** window open, `{"type":"text","text":"Yes, in stock"}`
- **THEN** `202`; message `status=queued`, `sender_type=user`; job sends; status → `sent` with `external_id`

#### Scenario: Send fails
- **WHEN** Meta returns an error
- **THEN** status `failed` + `error_code`, `error_message`; SSE `message.updated`

#### Scenario: R2 off
- **WHEN** salesperson with R2 off replies
- **THEN** `403 permission_denied`

### Requirement: 24-hour window
Free-form sends SHALL be blocked outside the window.

#### Scenario: WhatsApp window closed
- **WHEN** last customer message > 24h ago, text reply
- **THEN** `409 window_closed`; UI offers a template send (templates from `campaigns`)

#### Scenario: Instagram window closed
- **WHEN** last customer message > 24h ago
- **THEN** `409 window_closed`; composer disabled in UI

### Requirement: Delivery statuses
Status webhooks SHALL update outbound messages forward-only: `queued` → `sent` → `delivered` → `read`; `failed` from any.

#### Scenario: Out-of-order status
- **WHEN** `read` arrives before `delivered`
- **THEN** status `read`; later `delivered` ignored

### Requirement: Business isolation
Messages SHALL be readable and sendable only within the member's business.

#### Scenario: Send to other business chat
- **WHEN** member of A posts to a B conversation id
- **THEN** `404`; nothing queued
