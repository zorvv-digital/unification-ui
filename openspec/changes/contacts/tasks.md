# Tasks: contacts

Owner **TBD** (assigned later). Format: `owner · hours · depends · tests first`.

## 1. Database

- [ ] 1.1 Migration: `contacts`, `contact_field_definitions`, `contact_consent_events`, `contact_imports`, partial uniques, `pg_trgm` indexes. — TBD · 3h · identity-and-access 2.1, meta-channel-connection 2.1 · migration test (uniques)
- [ ] 1.2 Seed `birthday` system field on workspace creation. Scenario: Seeded. — TBD · 1h · 1.1 · 1 test

## 2. Identity resolution

- [ ] 2.1 `resolve_identity` (WA bsuid→wa_id→phone match; IG/Messenger; restore deleted; race-safe). Scenarios: New WhatsApp customer, No phone, Known customer, Imported contact messages, Instagram / Messenger, No cross-channel linking, Same customer two businesses. — TBD · 4h · 1.1 · 7 scenario tests + concurrency test
- [ ] 2.2 `upsert_from_phonebook` + `on_inbound_text` (opt-out keywords). Scenarios: STOP, Not exact, Opt-out in A. — TBD · 2h · 2.1 · 3 scenario tests

## 3. Contacts API

- [ ] 3.1 `GET /contacts` (tabs, counts, search, filters, cursor) + R4 masking serializer. Scenarios: Platform tab, Search, R4 off. — TBD · 4h · 2.1 · 3 scenario tests
- [ ] 3.2 `GET/POST/PATCH/DELETE /contacts/{id}` + consent events. Scenarios: Edit, Delete, Manual opt-in, Other business contact. — TBD · 3h · 3.1 · 4 scenario tests
- [ ] 3.3 Custom fields CRUD + value validation + `remove_field_values` job. Scenarios: Create, Duplicate key, Delete system field, Bad date, Other business field. — TBD · 3h · 1.2 · 5 scenario tests

## 4. Import / export

- [ ] 4.1 `imports/preview` + `POST /imports` (opt-in confirm, limits, store file). Scenarios: Not confirmed, Too large, Salesperson. — TBD · 3h · 3.2 · 3 scenario tests
- [ ] 4.2 `contacts.run_import` job (phone/date parsing, dedupe, update-fill, opted-out skip, batches, progress). Scenarios: Valid file, Local UAE number, Bad rows, Existing phone, Import opt-in, Re-import. — TBD · 4h · 4.1 · 6 scenario tests (fixture CSVs)
- [ ] 4.3 `GET /imports/{id}`, `errors.csv`, cleanup job. Scenario: Other business import. — TBD · 2h · 4.2 · 2 tests
- [ ] 4.4 `export.csv` streaming (R5, R4 masking, filters). Scenario: R5 off. — TBD · 2h · 3.1 · 2 tests

## 5. Web

- [ ] 5.1 `/contacts` page: tabs, search, filters, table, states. — TBD · 4h · 3.1 · Vitest states
- [ ] 5.2 Contact drawer: edit, custom fields, opt-in toggle, consent history, delete. — TBD · 3h · 5.1, 3.2 · Vitest form validation
- [ ] 5.3 Add contact modal. — TBD · 1h · 5.1 · Vitest
- [ ] 5.4 Import wizard (upload, map, confirm checkbox, progress via realtime, result). — TBD · 4h · 4.3 · Vitest + 1 Playwright (mocked API)
- [ ] 5.5 `/settings/contact-fields` page. — TBD · 2h · 3.3 · Vitest
