# Design: contacts

> Docs: [Contacts](../../../docs/product/features/contacts.md) · [0007](../../../docs/decisions/0007-contact-identity.md) · [Roles](../../../docs/product/roles.md) · [Compliance](../../../docs/integrations/meta/compliance.md) · [meta-channel-connection](../meta-channel-connection/design.md)

`[CONFIRMED]` = docs/PM. `[PROPOSED]` = awaiting PM (see Values to confirm).

## Decisions

- `[CONFIRMED]` One contact per channel conversation identity; no cross-channel linking/merge.
- `[CONFIRMED]` Phone never a key (WhatsApp may send BSUID only).
- `[CONFIRMED]` Custom fields (e.g. birthday) for personalised campaigns.
- `[CONFIRMED]` CSV import requires opt-in checkbox. WhatsApp marketing only to recorded opt-in.
- `[CONFIRMED]` Contacts grouped by platform. R4 phone visibility, R5 export.
- `[PROPOSED]` D1: identity columns on `contacts` (no separate identities table: 1 contact = 1 identity).
- `[PROPOSED]` D2: WhatsApp contact scoped to business (BSUID is portfolio-scoped, works across numbers); IG/Messenger contact scoped to channel account (IGSID/PSID are account-scoped).
- `[PROPOSED]` D3: imported WA contact matched to first inbound message by phone (wa_id = phone digits). Convenience match, not a key.
- `[PROPOSED]` D4: CSV import = WhatsApp contacts only (campaigns WhatsApp-only).
- `[PROPOSED]` D5: default country for local numbers = AE (+971), per business setting later.
- `[PROPOSED]` D6: opt-out keywords: `STOP`, `UNSUBSCRIBE`, `إيقاف`, `الغاء` (exact match, case-insensitive).
- `[PROPOSED]` D7: import = admin only (no R-rule covers it). Export = admin or R5.
- `[PROPOSED]` D8: soft delete; deleted contacts excluded everywhere; same identity messaging again → restored.
- `[PROPOSED]` D9: manual "Add contact" (WhatsApp phone) on the contacts page, with opt-in checkbox.

## Data model

Columns `[PROPOSED]`.

```
contacts
  id uuid PK · workspace_id FK CASCADE
  channel text ('whatsapp'|'instagram'|'messenger')
  channel_account_id FK NULL      -- required for IG/Messenger; NULL for WA (business-wide)
  external_id text NULL           -- IGSID | PSID
  bsuid text NULL · wa_id text NULL   -- WhatsApp
  phone_e164 text NULL · username text NULL · email text NULL
  display_name text NULL          -- editable; falls back to profile_name
  profile_name text NULL          -- from channel, updated on each message
  avatar_url text NULL
  fields jsonb default '{}'       -- custom field values by key
  opt_in_status text ('unknown'|'opted_in'|'opted_out') default 'unknown'
  opt_in_at · opted_out_at NULL
  source text ('inbound'|'csv'|'manual'|'phonebook')
  last_inbound_at NULL · deleted_at NULL · created_at · updated_at
  UNIQUE(workspace_id, bsuid) WHERE bsuid IS NOT NULL
  UNIQUE(workspace_id, wa_id) WHERE wa_id IS NOT NULL
  UNIQUE(channel_account_id, external_id) WHERE external_id IS NOT NULL
  INDEX(workspace_id, channel, last_inbound_at DESC) · INDEX(workspace_id, phone_e164)
  INDEX trigram on display_name/profile_name/username (pg_trgm) for search

contact_field_definitions
  id uuid PK · workspace_id · key text · label text
  type ('text'|'number'|'date'|'select') · options jsonb NULL · is_system bool
  position int · created_at · UNIQUE(workspace_id, key)

contact_consent_events
  id uuid PK · workspace_id · contact_id FK · status ('opted_in'|'opted_out')
  source ('manual'|'csv_import'|'keyword'|'api') · user_id NULL · import_id NULL
  note text NULL · created_at

contact_imports
  id uuid PK · workspace_id · created_by · filename · storage_path
  mapping jsonb · status ('queued'|'running'|'done'|'failed')
  total · created · updated · skipped · failed int
  errors jsonb (≤1000 rows: [{row, error, value}]) · created_at · finished_at
```
- CSV file kept 7 days then deleted `[PROPOSED]` (Storage port).

## Service (used by other modules)

```
resolve_identity(workspace_id, channel_account_id, channel, external_id=None, bsuid=None, wa_id=None,
                 username=None, profile_name=None) -> contact_id
  WA:   match bsuid → wa_id → (imported, no ids) phone_e164 == +wa_id → else create
  IG/Messenger: match (channel_account_id, external_id) → else create
  always: update profile_name/username, last_inbound_at; restore if soft-deleted
  race-safe: INSERT … ON CONFLICT DO NOTHING then SELECT
upsert_from_phonebook(workspace_id, entries[{wa_id, name}])   # Coexistence sync; source='phonebook'; opt_in unchanged
on_inbound_text(contact_id, text)                              # opt-out keyword check (D6); called by inbox ingest
get_campaign_audience(workspace_id, filter) -> contacts with opt_in_status='opted_in', not deleted
```

## API endpoints

`/api/v1`, Bearer, `X-Workspace-Id`.

### `GET /api/v1/contacts?channel=&q=&opt_in=&field.<key>=&cursor=&limit=50`
```json
{ "items": [ { "id": "k1…", "channel": "whatsapp", "display_name": "Ahmed", "profile_name": "Ahmed K",
  "phone": "+971 50 987 6543", "username": null, "email": null, "avatar_url": null,
  "opt_in_status": "opted_in", "fields": { "birthday": "1990-04-12" },
  "channel_account": { "id": "c1…", "display_name": "Al Noor Mobiles" },
  "last_inbound_at": "2026-12-21T09:00:00Z", "created_at": "…" } ],
  "next_cursor": "eyJ…", "counts": { "whatsapp": 812, "instagram": 140, "messenger": 33 } }
```
- No R4 → `phone` masked `"+971 50 *** **43"`, `q` ignores digits.
- Sort: `last_inbound_at DESC NULLS LAST`.

### `GET /api/v1/contacts/{id}` → contact + `consent_history[]` (last 20).
### `POST /api/v1/contacts` (D9)
```json
{ "display_name": "Fatima", "phone": "0551234567", "fields": { "birthday": "1995-08-01" }, "opt_in": true }
```
→ `201` contact (`channel=whatsapp`, `source=manual`). Existing phone → `409 contact_exists` + `id`.
### `PATCH /api/v1/contacts/{id}`
```json
{ "display_name": "Ahmed K", "email": "a@x.com", "fields": { "birthday": "1990-04-12" }, "opt_in_status": "opted_in" }
```
- `opt_in_status` change writes consent event. `opted_out` → `opted_in` manually allowed with `note` required `[PROPOSED]`.
### `DELETE /api/v1/contacts/{id}` → `204` (admin).
### Fields
- `GET /api/v1/contact-fields` → `{items:[{id,key,label,type,options,is_system,position}]}`
- `POST /api/v1/contact-fields {label,type,options?}` → `201` (admin)
- `PATCH /api/v1/contact-fields/{id} {label?,options?,position?}` (type immutable)
- `DELETE /api/v1/contact-fields/{id}` → `204`; removes key from all contacts' `fields` (job). System → `409`.
### Import
- `POST /api/v1/contacts/imports` multipart: `file` (CSV, UTF-8, ≤5 MB, ≤20 000 rows), `mapping` JSON, `opt_in_confirmed=true`
```json
// mapping: CSV header → target
{ "Name": "display_name", "Mobile": "phone", "Email": "email", "DOB": "fields.birthday", "Brand": "fields.preferred_brand", "Notes": null }
// 202
{ "id": "i1…", "status": "queued" }
```
- `POST /api/v1/contacts/imports/preview` multipart `file` → `{headers:[…], sample_rows:[[…]×5], suggested_mapping:{…}}` (no save).
- `GET /api/v1/contacts/imports/{id}` → `{status,total,created,updated,skipped,failed,errors:[{row:7,error:"invalid_phone",value:"abc"}]}`
- `GET /api/v1/contacts/imports/{id}/errors.csv`
### `GET /api/v1/contacts/export.csv?channel=&q=…` (admin/R5) → streamed CSV: name, channel, phone (masked if no R4), username, email, opt_in_status, custom fields…

### Errors
| Status | `error` | When |
|---|---|---|
| 403 | `forbidden` | delete/import/fields (not admin), export (no R5) |
| 404 | `not_found` | other business / deleted |
| 409 | `contact_exists` / `field_exists` / `system_field` | duplicates, system field |
| 413 | `file_too_large` | >5 MB or >20 000 rows |
| 422 | `validation_error` | bad phone/date/type, missing opt-in confirm; has `fields` |

## Import rules

- Phone: `phonenumbers.parse(raw, "AE")` → valid mobile → E.164; else `invalid_phone`.
- Date: accept `YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`; else `invalid_date`. Birthday year optional? → `--MM-DD` not supported v1 `[PROPOSED]`.
- Duplicate phone inside file → first wins, others `duplicate_in_file`.
- Existing contact (same phone_e164, WA) → fill empty fields only; opt-in → `opted_in` unless `opted_out` (`skipped_opted_out`).
- Unmapped columns ignored. Unknown `fields.x` → error at mapping time (`422`).
- Batches of 500 rows per transaction; progress published (`contacts.import.updated`).

## Background jobs

| Job | Trigger | Does |
|---|---|---|
| `contacts.run_import` | import created | process CSV, counts, errors |
| `contacts.remove_field_values` | field deleted | strip key from `fields` |
| `contacts.cleanup_import_files` | daily | delete CSVs >7 days |
| seed `birthday` field | workspace created (hook from identity-and-access) | insert system field |

## Screens and states

**`/contacts`**
- Tabs: WhatsApp (count) · Instagram · Messenger.
- Search box; filter chips: opt-in status, custom field (e.g. birthday month).
- Table: avatar, name, phone/username, opt-in badge, last message, channel account. Row click → right drawer.
- Buttons: "Add contact" (WA tab), "Import CSV" (admin), "Export" (admin/R5).
- States: loading skeleton · empty ("No contacts yet. They appear when customers message you, or import a CSV.") · no results.
- Drawer: editable name, email, custom fields, opt-in toggle (+note when re-opting-in), consent history, "Open chat" link (inbox), "Delete" (admin).

**Import wizard** (modal, 4 steps): 1 upload → 2 map columns (preview, suggested mapping) → 3 confirm: checkbox "I confirm these contacts agreed to receive WhatsApp messages from my business" (required) → 4 progress → result (counts + "Download errors").

**`/settings/contact-fields`** (admin): list, add, rename, reorder, delete (system field locked).

## Errors and edge cases

- BSUID arrives later for a wa_id contact → fill `bsuid`.
- wa_id missing (BSUID-only user) → no phone; campaigns can still send by BSUID if Meta supports `[PROPOSED]` verify.
- Two webhooks for a new customer at once → unique index + ON CONFLICT → one contact.
- Imported contact never messages → stays with no ids; campaigns send by phone.
- Excel CSV with BOM / `;` separator → detect with `csv.Sniffer`; strip BOM.
- Arabic names → UTF-8; Windows-1256 files → `422 encoding_unsupported` with hint `[PROPOSED]`.

## Security

- Every query filters `workspace_id`; isolation tests for list, get, patch, import, export, fields.
- R4 masking applied in serializer (single place) for API + export.
- Uploaded CSV stored outside web root; deleted after 7 days.
- Consent events immutable (no update/delete endpoint).

## Manual steps

1. Enable `pg_trgm` extension in Supabase (Database → Extensions) or via migration.
2. Prepare sample CSVs (valid, bad rows, Arabic, Excel export) in `tests/fixtures/contacts/`.

## AI-assistant steps

- Prompt: *"Implement task X.Y of openspec change contacts. Read AGENTS.md. Use ponytail + karpathy-guidelines. Test first; real Postgres."*

## Cross-spec assumptions

- meta-channel-connection calls `resolve_identity` + `upsert_from_phonebook`.
- unified-inbox calls `on_inbound_text` for WhatsApp texts; shows contact panel via `GET /contacts/{id}`.
- campaigns uses `get_campaign_audience`; birthday rule reads `fields.birthday`.
- identity-and-access provides `require_permission("R4"|"R5")`, admin check, and a workspace-created hook.
- tagging adds tags to contacts (its own table).

## Values to confirm

| # | Value | Proposed |
|---|---|---|
| 1 | Identity storage | columns on `contacts` |
| 2 | WA contact scope | business-wide; IG/Messenger per account |
| 3 | Import↔inbound match | by phone |
| 4 | Import channel | WhatsApp only |
| 5 | Default country | AE |
| 6 | Opt-out keywords | STOP, UNSUBSCRIBE, إيقاف, الغاء |
| 7 | Import permission | admin only |
| 8 | Delete | soft; restored on new message |
| 9 | Manual add contact | yes, WA only |
| 10 | Import limits | 5 MB, 20 000 rows |
| 11 | Existing contact on import | fill empty fields only |
| 12 | Re-opt-in after opt-out | manual with note |
| 13 | Date formats | YYYY-MM-DD, DD/MM/YYYY, DD-MM-YYYY |
| 14 | CSV retention | 7 days |
| 15 | Page size | 50, cursor |
| 16 | Error rows stored | first 1000 |
| 17 | Search | pg_trgm |
