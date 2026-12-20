# Proposal: contacts

> Docs: [Contacts](../../../docs/product/features/contacts.md) · [0007](../../../docs/decisions/0007-contact-identity.md) · [Data model](../../../docs/architecture/data-model.md) · [Roles](../../../docs/product/roles.md) · [Compliance](../../../docs/integrations/meta/compliance.md) · [Campaigns](../../../docs/product/features/campaigns.md)

## Why

Inbox, campaigns, tags and AI need one record per customer per channel, with custom fields (birthday) and opt-in status for WhatsApp marketing.

## What Changes

- `contacts`: one row per channel identity (WhatsApp BSUID/wa_id, IGSID, PSID); phone optional; no cross-channel linking.
- `resolve_identity` service used by webhook processing.
- Custom field definitions per business; `birthday` seeded.
- Opt-in status + history (WhatsApp marketing).
- Contacts page: list grouped by platform, search, filter, detail edit.
- CSV import (WhatsApp contacts) with mandatory opt-in checkbox; error report.
- CSV export (R5). Phone masking (R4 off).
- Coexistence phonebook sync upsert.

**Out:** conversations/messages (unified-inbox), tags (tagging), campaign audiences (campaigns), cross-channel merge (never, 0007).

## Capabilities

### New Capabilities
- `contacts/records`: identity resolution, list, view, edit, delete.
- `contacts/custom-fields`: field definitions + values.
- `contacts/consent`: opt-in / opt-out.
- `contacts/import-export`: CSV import + export.

### Modified Capabilities
- None.

## Impact

- Tables: `contacts`, `contact_field_definitions`, `contact_consent_events`, `contact_imports`.
- Deps `[PROPOSED]`: `phonenumbers` (api).
- Depends on `setup-foundation`, `identity-and-access`, `meta-channel-connection` (calls `resolve_identity`).
