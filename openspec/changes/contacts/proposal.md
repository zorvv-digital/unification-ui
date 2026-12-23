# Proposal: contacts

> Docs: [Contacts](../../../docs/product/features/contacts.md) · [Campaigns](../../../docs/product/features/campaigns.md) · [Roles](../../../docs/product/roles.md) · [0007](../../../docs/decisions/0007-contact-identity.md)

## Why

Inbox, tags, campaigns and the AI need one record per customer per channel.

## What Changes

- Contacts created automatically from channel messages; our own ID.
- Contacts page (table, search, filters) + details panel on the right.
- "+ New contact": WhatsApp only, one at a time.
- Birthday built in + up to 10 custom fields, defined by the admin.
- "Agreed to offers" yes/no on WhatsApp contacts; STOP → No.
- Delete = hide contact + chat; both return when the customer messages again.

**Out:** CSV import (dropped 2026-12-23), linking a person across channels (0007), permanent erase.

## Capabilities

### New Capabilities
- `contacts/records`, `contacts/custom-fields`, `contacts/consent`

### Modified Capabilities
- None.

## Impact

- Tables: `contacts`, `contact_fields`, `contact_consent_events`. Dep `[PROPOSED]`: `phonenumbers`.
- Depends on `identity-and-access`, `meta-channel-connection`.
