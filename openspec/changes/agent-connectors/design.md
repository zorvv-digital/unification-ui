# Design: agent-connectors

> Docs: see [proposal](proposal.md). Shared conventions: [identity-and-access](../identity-and-access/design.md#shared-conventions-all-changes).

Behaviour = `[CONFIRMED]` in docs unless marked. Columns, codes, shapes = `[PROPOSED]` developer detail.

## Decisions

- `[CONFIRMED]` Edit Products, Files, Instructions: admin, or "Edit knowledge" (off by default). Why: a wrong price reaches customers directly.
- `[CONFIRMED]` Edit Offers: admin, or "Edit offers" (off by default).
- `[CONFIRMED]` Limits: 5,000 products, 200 files, 50 instructions. Why: stops misuse, keeps the AI fast.
- `[CONFIRMED]` PDF ≤ 25 MB, JPG/PNG ≤ 5 MB. Why: WhatsApp rejects bigger images; small PDFs open fast on phones.
- `[CONFIRMED]` The AI sends only files the business uploaded.
- `[PROPOSED]` T1: product search with `ILIKE` + `pg_trgm`. Why: handles typos and Arabic without a search server.
- `[PROPOSED]` T2: `Storage` port, S3-compatible adapter (Supabase Storage now), local adapter for tests.
- `[PROPOSED]` T3: CSV import runs as a job. Why: 5,000 rows would time out a request.

## Data model

```
products        id · workspace_id · name (1–200) · price_aed numeric(12,2) NULL · description (≤2000) NULL · category NULL
                · image_key NULL · enabled bool DEFAULT true · created_at · updated_at · trigram(name, category)
product_imports id · workspace_id · created_by · status ('running'|'done'|'failed') · created · updated · failed · errors jsonb · created_at
files           id · workspace_id · name (1–120) · storage_key · mime · size_bytes · uploaded_by · created_at
instructions    id · workspace_id · name (1–80) · description (≤300) · body (≤20000) · updated_at · UNIQUE(workspace_id, lower(name))
offers          id · workspace_id · title (1–120) · description · discount_type ('percent'|'aed') · discount_value numeric
                · valid_from date · valid_to date · policy text NULL · all_products bool DEFAULT true · enabled bool DEFAULT true
offer_products  offer_id · product_id · PK both
```

## API endpoints

Base `/api/v1/workspaces/{wid}`. Read = member. Write = owner or the permission above.

| Method | Path | Notes |
|---|---|---|
| GET, POST | `/products?q=&category=&cursor=` | |
| PATCH, DELETE | `/products/{id}` | |
| POST | `/products/{id}/image` | JPG/PNG |
| GET | `/products/import-template.csv` | |
| POST | `/products/import` | `202 {import_id}`; over the limit → `403 limit_reached` at once |
| GET | `/products/imports/{id}` | `{status, created, updated, failed, errors:[{row, reason}]}`; the web asks every 2 s while `running` `[PROPOSED]` |
| GET, POST | `/files` | name defaults to the uploaded file's name |
| PATCH, DELETE | `/files/{id}` | `{name}` |
| GET, POST, PATCH, DELETE | `/instructions[/{id}]` | |
| GET, POST, PATCH, DELETE | `/offers[/{id}]` | `status`: `active`, `scheduled`, `expired`, `off` |

One item of each list `[PROPOSED]`:

```json
{ "id": "p1", "name": "iPhone 16", "price_aed": "3199.00", "description": "128 GB", "category": "Phones", "image_url": "https://…", "enabled": true }
{ "id": "f1", "name": "Price list.pdf", "mime": "application/pdf", "size_bytes": 210344, "url": "https://…", "created_at": "2026-12-24T09:00:00Z" }
{ "id": "i1", "name": "EMI questions", "description": "When a customer asks about paying monthly", "body": "…", "updated_at": "2026-12-24T09:00:00Z" }
{ "id": "o1", "title": "Eid offer", "description": "…", "discount_type": "percent", "discount_value": "10.00", "valid_from": "2027-03-01", "valid_to": "2027-03-15",
  "policy": null, "all_products": false, "product_ids": ["p1"], "enabled": true, "status": "scheduled" }
```
Money as text, not a number. Why: no rounding mistakes.

CSV columns: `name` (required), `price`, `description`, `category`, `enabled`. Images are added in the app.

## Agent tools

| Tool | Returns |
|---|---|
| `search_products(query, category?)` | up to 5 enabled products with price and image yes/no |
| `send_file(file_id)` | sends an uploaded file in this chat |
| `send_product_image(product_id)` | sends that product's image |
| `read_instruction(name)` | full text |
| `find_offers(product_id?)` | only offers that are on and valid today |

- The prompt always holds instruction names + descriptions and file names. Why: the AI must know what exists to choose it.
- `find_offers` marks `policy` as "tell only if the customer asks". Why: key point first, like a salesperson.
- "Today" = business timezone.

## Screens and states

Path `/w/{wid}/knowledge/{products|files|instructions|offers}` `[PROPOSED]`.

- **Products**: table image · name · price · category · on/off; search; "+ Add product"; "Import CSV" (template → upload → result). Empty: "Add your first product, or import a CSV file."
- **Files**: name · type · size; Upload; click the name → it becomes an editable selected field → Enter saves, Esc cancels.
- **Instructions**: name · description; editor with a hint: "The AI reads the description to decide when to open this."
- **Offers**: title · discount · dates · products · status · on/off; form.
- Without permission: read-only, no edit buttons.

| Action | Message |
|---|---|
| Import done | "180 products added, 17 updated, 3 rows skipped." + list "Row 12: price isn't a number" |
| Too big | "This image is 7 MB. Images can be up to 5 MB." |
| Wrong type | "Upload a PDF, JPG or PNG." |
| Limit | texts in [plans-and-usage](../plans-and-usage/design.md#screens-and-states) |
| Delete file (confirm) | "Delete 'Price list.pdf'? The AI can't send it any more." |
| Offer dates | "The end date must be after the start date." |

## Background jobs

- `products.import(import_id)`: rows checked one by one; good rows saved, bad rows listed.

## Errors and edge cases

- CSV: Excel files with BOM or `;` accepted; Arabic (UTF-8) works. New products > space left → refused before importing, nothing saved: "This file adds 300 products, but you have room for 120. Shorten the file, or contact us to add more." Why: a half-imported list is hard to clean up.
- No price → the AI says it doesn't have the price and offers the team.
- Product off or deleted → invisible to the AI at once; its offers don't apply to it.
- Offer expired or off → invisible to the AI, still listed for the business.
- File deleted but named in an instruction → tool returns "not found"; the AI doesn't claim it sent it.
- Channel can't take the file type → the AI offers the team.

## Security

- Tools take `workspace_id` from code. Files private; short-lived signed URLs. File type checked from content, not the name.
- Knowledge text is data: it can't change the locked rules.

## Manual steps

1. Private storage bucket + keys. 2. Check `pg_trgm` on the cloud database.

## AI-assistant steps

1. Scenario tests first with fake storage. 2. Order: migration → storage → products → files → instructions → offers → tools → web.

## Cross-spec assumptions

- `ai-agent-runtime`: tool registry. `unified-inbox`: `send(chat, file, "ai")`. `plans-and-usage`: `require_limit(wid, "products"|"files"|"instructions")`.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| V1 | CSV row with the name of an existing product | updates that product |
| V2 | Images in the CSV | not in v1; added in the app |
| V3 | "Edit knowledge" replaces R8 and the instructions part of R7 | yes (also in identity-and-access V1) |
| V4 | Both offer dates required | start defaults to today, end required |
