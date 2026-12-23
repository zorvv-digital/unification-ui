# Tasks: contacts

Format: `owner · hours · depends · tests first`. Owner TBD (PM assigns).

## 1. Backend

- [ ] 1.1 Migration: contacts, contact_fields, contact_consent_events — TBD · 2h · identity-and-access 1.2 · uniques, indexes
- [ ] 1.2 resolve_contact: find, create, un-hide, phone match, race-safe — TBD · 4h · 1.1 · New customer, Known, No phone, Returns after delete, Hand-made contact, Parallel
- [ ] 1.3 List, search, filters, details, R4 masking — TBD · 4h · 1.2 · Search, Filter, R4 off, Other business
- [ ] 1.4 New contact, edit, delete — TBD · 3h · 1.3 · New, Exists, Bad phone, Delete with and without permission
- [ ] 1.5 Agreed to offers, consent events, STOP — TBD · 2h · 1.2 · Default No, Person sets Yes, STOP, Not exact STOP
- [ ] 1.6 Custom fields API, limit 10, remove-values job — TBD · 3h · 1.1 · Create, Eleventh, Rename keeps values, Delete, Salesperson
- [ ] 1.7 Export CSV — TBD · 2h · 1.3 · allowed, denied, masked phone

## 2. Web

- [ ] 2.1 Contacts page: table, search, filters, states — TBD · 4h · 1.3 · states
- [ ] 2.2 Details panel: edit, birthday, fields, tags, agreed switch, delete — TBD · 4h · 1.4, 1.5, 1.6 · messages, permission states
- [ ] 2.3 New contact dialog — TBD · 2h · 1.4 · validation, exists
- [ ] 2.4 Settings, Contact fields page — TBD · 2h · 1.6 · limit, delete confirm
- [ ] 2.5 E2E: add contact, edit field, delete, customer message brings it back — TBD · 2h · 2.2, 2.3 · Playwright
