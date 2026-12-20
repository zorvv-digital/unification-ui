# Spec Delta

## Purpose

`Channel` port: one interface for sending on WhatsApp, Instagram, Messenger. Used by inbox, AI agent, campaigns.

## ADDED Requirements

### Requirement: Send message
`Channel.send(channel_account, recipient, OutboundMessage)` SHALL call the right Meta API and return the Meta message id.

#### Scenario: WhatsApp text
- **WHEN** send text to a WA contact
- **THEN** `POST /{phone_number_id}/messages`; returns `wamid`

#### Scenario: Instagram / Messenger text
- **WHEN** send text to IGSID / PSID
- **THEN** Send API called; returns `message_id`

#### Scenario: Template
- **WHEN** WA template with variables
- **THEN** `type=template` payload sent

### Requirement: Meta errors mapped
Meta errors SHALL map to typed errors: `WindowClosed`, `RateLimited`, `TokenInvalid`, `RecipientInvalid`, `MetaError`.

#### Scenario: Token invalid
- **WHEN** Meta returns code 190
- **THEN** `TokenInvalid` raised; channel status `needs_reauth`

#### Scenario: Outside window
- **WHEN** WA error 131047 / Messenger-IG window error
- **THEN** `WindowClosed` raised

### Requirement: Disconnected channel
Sending SHALL fail fast on non-`connected` channels.

#### Scenario: Disconnected
- **WHEN** send via `disconnected` channel
- **THEN** `ChannelUnavailable`; no Meta call

### Requirement: Business isolation
Send SHALL refuse a recipient contact from another business.

#### Scenario: Cross-business
- **WHEN** A's channel + B's contact
- **THEN** `ValueError`; no Meta call
