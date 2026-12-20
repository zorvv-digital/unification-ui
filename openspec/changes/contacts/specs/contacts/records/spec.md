# Spec Delta

## Purpose

One contact per customer per channel identity. Phone optional, never the key.

## ADDED Requirements

### Requirement: Resolve identity
`contacts.service.resolve_identity` SHALL return an existing contact or create one, matched by channel identity.

#### Scenario: New WhatsApp customer
- **WHEN** first message with BSUID `X`, wa_id `9715…`
- **THEN** contact created: `channel=whatsapp`, `bsuid=X`, `wa_id`, `phone_e164`, `display_name` from profile, `source=inbound`

#### Scenario: No phone
- **WHEN** WhatsApp event has BSUID only
- **THEN** contact created with `phone_e164` null

#### Scenario: Known customer
- **WHEN** later message with same BSUID or same wa_id
- **THEN** same contact returned; BSUID filled if it was missing

#### Scenario: Imported contact messages
- **WHEN** imported WA contact (phone, no ids) messages with matching wa_id
- **THEN** imported record gets `wa_id`/`bsuid`; no duplicate

#### Scenario: Instagram / Messenger
- **WHEN** message from IGSID / PSID
- **THEN** contact keyed by `(channel_account_id, external_id)`; no phone

#### Scenario: No cross-channel linking
- **WHEN** same person writes on WhatsApp and Instagram
- **THEN** two separate contacts

### Requirement: List contacts
`GET /api/v1/contacts` SHALL list contacts by platform with search, filters, cursor pagination.

#### Scenario: Platform tab
- **WHEN** `?channel=instagram`
- **THEN** only Instagram contacts

#### Scenario: Search
- **WHEN** `?q=ahmed` or `?q=050123`
- **THEN** matches on name, username, phone, email

### Requirement: Phone visibility (R4)
Users without R4 SHALL see masked phones in every contacts response.

#### Scenario: R4 off
- **WHEN** salesperson without R4 lists contacts
- **THEN** `phone` = `"+971 50 *** **67"`; search by phone disabled

### Requirement: Edit and delete
Members SHALL edit name, email, custom fields; only admin SHALL delete.

#### Scenario: Edit
- **WHEN** `PATCH /contacts/{id} {"display_name":"Ahmed K"}`
- **THEN** `200`; saved

#### Scenario: Delete
- **WHEN** admin deletes
- **THEN** `204`; contact hidden (soft delete); excluded from campaigns

### Requirement: Business isolation
Contacts SHALL be visible only inside their business.

#### Scenario: Other business contact
- **WHEN** member of A requests B's contact id
- **THEN** `404`

#### Scenario: Same customer, two businesses
- **WHEN** one person messages A and B
- **THEN** two contacts, one per business
