# Tasks: agent-connectors

Owner `TBD` (assigned later). Format: `owner · hours · depends · tests first`.

## 1. Data and storage

- [ ] 1.1 Migration: `products`, `files`, `instructions`, `pg_trgm`, indexes, uniques. — TBD · 2h · identity-and-access 2.1 · migration test
- [ ] 1.2 `Storage` port + local adapter. — TBD · 2h · setup-foundation 1.2 · put/get_url/delete tests
- [ ] 1.3 S3 adapter (Supabase Storage endpoint). — TBD · 2h · 1.2 · moto/minio-free unit with stubbed client; manual check

## 2. Instructions

- [ ] 2.1 CRUD endpoints + validation + R7 + seed "faq" on workspace create. — TBD · 3h · 1.1, identity rules · instructions scenarios (create, duplicate, too long, 403)
- [ ] 2.2 `instruction_index` + `read_instruction` tool. — TBD · 1h · 2.1, ai-agent-runtime 3.1 · "Index", "Read", disabled/other business

## 3. Files

- [ ] 3.1 Upload/list/edit/delete/url endpoints; MIME sniff; size limits; R8. — TBD · 3h · 1.1, 1.2 · files scenarios
- [ ] 3.2 `send_file` tool → inbox `send_media`. — TBD · 2h · 3.1, unified-inbox send_media · "Sent", "Unknown file", other business

## 4. Products

- [ ] 4.1 CRUD endpoints + search (ILIKE + trgm) + R7. — TBD · 3h · 1.1 · create, 403, bad price, search ranking
- [ ] 4.2 CSV import + template. — TBD · 3h · 4.1 · import, bad rows, BOM, sku upsert
- [ ] 4.3 `search_products`, `get_product` tools. — TBD · 2h · 4.1, ai-agent-runtime 3.1 · search, inactive hidden, other business

## 5. UI

- [ ] 5.1 Instructions list + editor. — TBD · 3h · 2.1 · Vitest states
- [ ] 5.2 Files library page + upload dialog. — TBD · 3h · 3.1 · Vitest states
- [ ] 5.3 Products table + drawer + import dialog. — TBD · 4h · 4.1, 4.2 · Vitest states; Playwright import

## 6. Isolation

- [ ] 6.1 Cross-business tests for all endpoints + tools. — TBD · 2h · 2.2, 3.2, 4.3 · isolation scenarios
