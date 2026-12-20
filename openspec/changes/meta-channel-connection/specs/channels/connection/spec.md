# Spec Delta

## Purpose

Business connects/disconnects WhatsApp, Instagram, Messenger accounts.

## ADDED Requirements

### Requirement: Connect WhatsApp
`POST /api/v1/channels/whatsapp/connect` SHALL exchange the Embedded Signup code, subscribe our app to the WABA, register the number (non-Coexistence) and create a `channel_accounts` row with status `connected`.

#### Scenario: Connected
- **WHEN** admin finishes Embedded Signup; posts `{code, waba_id, phone_number_id, coexistence:false}`
- **THEN** `201`; row type `whatsapp`, status `connected`, token stored encrypted; `subscribed_apps` + `register` called

#### Scenario: Coexistence
- **WHEN** posted with `coexistence:true`
- **THEN** `201`; `register` NOT called; `contacts_sync` + `history_sync` jobs enqueued; `history_import_status` = `pending`

#### Scenario: Expired code
- **WHEN** Meta rejects the code
- **THEN** `400 meta_code_invalid`; no row

### Requirement: Connect Instagram
`GET /api/v1/channels/instagram/start` → Instagram authorize; callback SHALL store a long-lived token and subscribe to messaging webhooks.

#### Scenario: Connected
- **WHEN** user approves on Instagram; callback with valid `code` + `state`
- **THEN** row type `instagram`, status `connected`; redirect `/settings/channels?connected=instagram`

#### Scenario: Bad state
- **WHEN** callback `state` unknown/expired
- **THEN** redirect with `error=session_expired`; no row

### Requirement: Connect Messenger
Code from Facebook Login for Business SHALL list the user's Pages; selecting one SHALL store its Page token and subscribe the Page.

#### Scenario: Pick page
- **WHEN** `POST /channels/messenger/pages {code}` then `POST /channels/messenger/connect {session_id, page_id}`
- **THEN** row type `messenger`, status `connected`; Page subscribed

#### Scenario: No pages
- **WHEN** user manages no Pages
- **THEN** `200 {pages: []}`; UI explains a Page is required

### Requirement: Permission to connect
Only owner/admin or a salesperson with R9 SHALL connect/disconnect.

#### Scenario: No R9
- **WHEN** salesperson without R9 calls any connect/disconnect endpoint
- **THEN** `403 forbidden`

### Requirement: One business per account
A Meta number/IG account/Page SHALL be connected to at most one business at a time.

#### Scenario: Already used
- **WHEN** business B connects a number connected to business A
- **THEN** `409 channel_in_use`; A unaffected

### Requirement: List channels
`GET /api/v1/channels` SHALL return the business's channels with status; never tokens.

#### Scenario: List
- **WHEN** member calls it
- **THEN** `200`; items without any token field

### Requirement: Disconnect
`DELETE /api/v1/channels/{id}` SHALL unsubscribe webhooks, delete the token, set status `disconnected`; message history stays.

#### Scenario: Disconnect
- **WHEN** admin disconnects
- **THEN** `204`; token null; Meta unsubscribe called; conversations kept

#### Scenario: Reconnect
- **WHEN** same account connected again by same business
- **THEN** same row reused, status `connected`; old conversations continue

### Requirement: Token health
Expired/revoked tokens SHALL set status `needs_reauth`; Instagram tokens SHALL be refreshed before expiry.

#### Scenario: Revoked
- **WHEN** Meta returns token error (code 190) on any call
- **THEN** status `needs_reauth`; realtime event `channel.updated`

#### Scenario: IG refresh
- **WHEN** daily job finds IG token expiring within 7 days
- **THEN** token refreshed; `token_expires_at` updated

### Requirement: Business isolation
Channel endpoints SHALL act only on the caller's business.

#### Scenario: Other business channel
- **WHEN** admin of A calls `DELETE /channels/{id}` for B's channel
- **THEN** `404`; B's channel unchanged
