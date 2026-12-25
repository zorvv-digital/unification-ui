# Tasks: agent-connectors

Format: `owner · hours · depends · tests first`. Owner TBD (PM assigns).

## 1. Backend

- [x] 1.1 Migration: products, imports, files, instructions, offers, offer_products — TBD · 2h · identity-and-access 1.2 · uniques, indexes
- [x] 1.2 Storage port, S3 adapter, local adapter, signed URLs, content type check — TBD · 3h · setup-foundation · upload, wrong type, too big
- [x] 1.3 Products API with search, image, on/off, limit — TBD · 4h · 1.1, 1.2 · Create, Search with typo, Limit, No permission, Other business
- [x] 1.4 Product CSV import job and template — TBD · 4h · 1.3 · Good file, Bad rows, Existing name, Excel file, Over limit
- [x] 1.5 Files API with rename — TBD · 2h · 1.2 · Upload, Rename, Delete, Limit
- [x] 1.6 Instructions API — TBD · 2h · 1.1 · Create, Duplicate name, Limit, No permission
- [x] 1.7 Offers API with status and products — TBD · 3h · 1.3 · Percent, AED, Expired, Off, Own permission
- [ ] 1.8 Agent tools for products, files, instructions, offers — TBD · 4h · 1.3, 1.5, 1.6, 1.7, ai-agent-runtime 1.4 · Off product hidden, Expired offer hidden, File sent, Other business

## 2. Web

- [ ] 2.1 Knowledge menu with tabs and read-only mode — TBD · 1h · 1.3 · permission states
- [ ] 2.2 Products tab with form and image — TBD · 4h · 1.3 · states, validation
- [ ] 2.3 CSV import dialog — TBD · 3h · 1.4 · progress, row errors
- [ ] 2.4 Files tab with upload and inline rename — TBD · 3h · 1.5 · Enter, Esc, too big
- [ ] 2.5 Instructions tab and editor — TBD · 3h · 1.6 · states
- [ ] 2.6 Offers tab and form — TBD · 3h · 1.7 · dates, status
- [ ] 2.7 E2E: import products, add offer, AI quotes the right price and offer — TBD · 2h · 1.8, 2.3, 2.6 · Playwright, fake LLM
