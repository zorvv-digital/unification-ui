# Design: contacts

> Docs: see [proposal](proposal.md). Shared conventions: [identity-and-access](../identity-and-access/design.md#shared-conventions-all-changes).

Behaviour = `[CONFIRMED]` in docs unless marked. Columns, codes, shapes = `[PROPOSED]` developer detail.

## Decisions

- `[CONFIRMED]` One contact per channel conversation; never merged across channels.
- `[CONFIRMED]` Our UUID is the key; phone, BSUID, IG/Messenger IDs are plain fields. Why: WhatsApp may hide the phone.
- `[CONFIRMED]` Max 10 custom fields besides birthday; can be raised later. Why: more makes the panel too long to fill in.
- `[CONFIRMED]` Only the admin creates, renames, deletes fields. Why: avoids "City", "city", "Location".
- `[PROPOSED]` T1: WhatsApp contact is unique per business; IG/Messenger per connected account. Why: Meta's IG/Messenger IDs differ per account.
- `[PROPOSED]` T2: a hand-made contact is matched to the first inbound message by phone. Why: avoids a duplicate.

## Data model

```
contacts  id uuid PK · workspace_id FK · channel ('whatsapp'|'instagram'|'messenger') · channel_account_id FK NULL
          · external_id NULL (IG/Messenger) · bsuid NULL · wa_id NULL · phone_e164 NULL · username NULL
          · name NULL · profile_name NULL · avatar_url NULL · birthday date NULL · fields jsonb DEFAULT '{}'
          · agreed_to_offers bool DEFAULT false · source ('inbound'|'manual'|'phonebook')
          · first_inbound_at NULL · last_message_at NULL · hidden_at NULL · hidden_by NULL · created_at
          UNIQUE(workspace_id, bsuid) · UNIQUE(workspace_id, wa_id) · UNIQUE(channel_account_id, external_id)  (all WHERE NOT NULL)
          INDEX(workspace_id, last_message_at DESC) · trigram(name, profile_name)
contact_fields  id · workspace_id · label (1–40) · position · created_at · UNIQUE(workspace_id, lower(label))
contact_consent_events  id · workspace_id · contact_id · agreed bool · source ('person'|'new_contact'|'stop') · user_id NULL · created_at
```
- `fields` keyed by `contact_fields.id`. Why: renaming a field keeps its values.
- Consent events kept. Why: proof of who agreed and when, if Meta asks.

## API endpoints

Base `/api/v1/workspaces/{wid}`.

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/contacts?q=&channel=&tag_id=&cursor=` | member | newest message first, 50 per page |
| GET | `/contacts/{id}` | member | includes `conversation_id` for Open chat |
| POST | `/contacts` `{name, phone, agreed_to_offers}` | `chats.reply` | WhatsApp only; `409 contact_exists` + id |
| PATCH | `/contacts/{id}` `{name?, birthday?, fields?, agreed_to_offers?}` | member | |
| DELETE | `/contacts/{id}` | owner, `contacts.delete` | hides contact + chat |
| GET | `/contacts/export.csv` | owner, `contacts.export` | same filters as the list |
| GET | `/contact-fields` | member | `{items:[{id,label,position,contacts_with_value}], used, limit}` `[PROPOSED]`. Why: "3 of 10 used" and "removed from 214 contacts" |
| POST, PATCH, DELETE | `/contact-fields[/{id}]` | owner | `403 limit_reached` at 10 |

```json
{ "id": "k1", "channel": "whatsapp", "name": "Sara", "phone": "+971509876543", "birthday": "1995-08-01",
  "agreed_to_offers": true, "tags": [{"id": "t1", "name": "Phones", "ai": true}],
  "fields": {"f1": "Dubai"}, "last_message_at": "2026-12-24T09:00:00Z", "conversation_id": "c1" }
```
- `name` = saved name, else the channel's profile name, else username, else phone (masked without R4) `[PROPOSED]`. Why: every screen shows the same name; never an empty row.
- No R4 → `phone` masked in list, details and export; phone search ignored.

## Service for other modules

```
resolve_contact(channel_account, ids, profile) -> contact   # find or create; un-hides; race-safe (ON CONFLICT)
on_customer_text(contact, text)                             # STOP → agreed_to_offers = false
count_new_leads(wid, start, end)                            # first_inbound_at in range
```

## Screens and states

- **`/w/{wid}/contacts`**: table name · channel · phone · tags · last message; search by name or phone; channel and tag filters; "+ New contact". Empty: "No contacts yet. They appear here when customers message you."
- **Details (right side)**: name, channel, phone (empty for IG/Messenger, hint "Meta doesn't share the number"), tags (+), birthday, custom fields, "Agreed to offers" (WhatsApp), **Open chat**, Delete.
- **New contact**: name, WhatsApp number, "This person agreed to receive offers". After save: "Contact added. The first message must be an approved template." + "Send template".
- **`/w/{wid}/settings/contact-fields`** (admin): list, add, rename, delete; "3 of 10 used".

| Action | Message |
|---|---|
| Delete (confirm) | "Delete Sara? The contact and chat will be hidden. If Sara messages again, both come back." |
| Delete field (confirm) | "Delete 'City'? Its value will be removed from 214 contacts." |
| Phone exists | "This number is already saved as Sara." + Open |
| Bad phone | "Enter a valid number, for example 050 123 4567." |
| Field limit | "You've reached 10 fields. Delete one to add another." |

## Background jobs

- `contacts.remove_field_values(field_id)`: after a field is deleted. Why a job: may touch thousands of rows.

## Errors and edge cases

- Two first messages at once → unique index → one contact.
- Local number `0501234567` → read as UAE (+971).
- STOP: message is exactly STOP, any letter case → No. Later "Yes" only by a person again.
- Hidden contacts: not in lists, search, campaigns, birthday sends.

## Security

- Every query filters `workspace_id`. R4 masking in one serializer so no endpoint forgets it.

## Manual steps

- `pg_trgm` extension enabled by the migration; check it is allowed on Supabase.

## AI-assistant steps

1. Scenario tests first on real Postgres. 2. Order: migration → `resolve_contact` → API → fields → web.

## Cross-spec assumptions

- `unified-inbox` calls `resolve_contact`, `on_customer_text`; hides the chat when `hidden_at` is set. `tagging` supplies tags. `campaigns` reads `agreed_to_offers`.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| V1 | "Delete contacts" default for salespeople | off |
| V2 | Arabic opt-out words next to STOP | also إيقاف |
| V3 | Export file | CSV with the columns of the page + custom fields |
| V4 | Custom field type in v1 | text only, keeps it simple |
