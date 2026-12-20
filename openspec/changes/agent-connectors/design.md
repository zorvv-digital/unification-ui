# Design: agent-connectors

> Docs: see [proposal](proposal.md). `[CONFIRMED]` = docs/PM; `[PROPOSED]` = awaiting PM (all in Values to confirm).

## Decisions

- `[CONFIRMED]` v1 connectors: Products catalog, Files library, Instructions (all built-in). Shopify/Gmail/MCP later.
- `[CONFIRMED]` Instructions = plain text, instead of RAG; agent always sees name + description; reads full text only when relevant.
- `[CONFIRMED]` Instructions say which file to send when; agent sends with `send_file`.
- `[CONFIRMED]` R7 = edit agents, playbook, instructions. R8 = upload files.
- `[PROPOSED]` D1: Products editable by admin + R7 (no separate rule).
- `[PROPOSED]` D2: Storage = S3-compatible adapter (Supabase Storage now; AWS S3 later); local-disk adapter for dev/tests. App hosts (Render/AWS) have ephemeral disks.
- `[PROPOSED]` D3: Product search = `ILIKE` on name/sku/category + `pg_trgm` similarity ranking (works for Arabic text). No embeddings.
- `[PROPOSED]` D4: Instruction `name` = slug (`a-z0-9-`, ≤50), shown to agent; `title` for humans.
- `[PROPOSED]` D5: Seed one empty example instruction "faq" on workspace create.
- `[PROPOSED]` D6: Product images: optional `image_file_id` → files library; agent can send via `send_file`.
- `[PROPOSED]` D7: Delete product = soft (`active=false`); delete file/instruction = hard.

## Data model

All: UUID PK, `workspace_id NOT NULL FK CASCADE`, `created_at`, `updated_at`.

```
products      id · workspace_id · name text(1–200) · description text ≤ 2000 NULL · sku text NULL
              · category text NULL · price numeric(12,2) NULL · currency char(3) default 'AED'
              · in_stock bool default true · active bool default true
              · image_file_id uuid NULL FK files SET NULL · attributes jsonb default '{}' (e.g. {"color":"black"})
              UNIQUE(workspace_id, sku) WHERE sku IS NOT NULL
              INDEX gin_trgm(name), gin_trgm(sku)
files         id · workspace_id · name text(1–100) · description text ≤ 300 · storage_key text
              · mime_type text · size_bytes int · uploaded_by uuid
              UNIQUE(workspace_id, name)
instructions  id · workspace_id · name text slug ≤ 50 · title text ≤ 100 · description text ≤ 300
              · body text ≤ 20 000 · enabled bool default true · updated_by uuid
              UNIQUE(workspace_id, name)
```
Limits `[PROPOSED]`: 5 000 products, 200 files, 50 instructions per workspace (plan allowances may override).

## Ports

```
app/ports/storage.py            Storage.put(key, bytes, mime) · get_url(key, ttl) -> signed URL · delete(key)
app/adapters/storage/s3.py      boto3, endpoint from env (Supabase Storage S3 endpoint)
app/adapters/storage/local.py   dev/tests
```
Key format: `ws/{workspace_id}/files/{file_id}/{safe_filename}`.

## Agent tools (registered in `Tools`)

```json
[
 { "name": "search_products", "description": "Search the product catalog by text. Use before quoting any price or stock.",
   "params": { "query": "string", "category": "string|null" },
   "returns": [ { "id": "…", "name": "iPhone 16 128GB", "price": "3399.00", "currency": "AED", "in_stock": true,
                  "category": "Phones", "description": "≤300 chars", "has_image": true } ] },
 { "name": "get_product", "params": { "id": "uuid" },
   "returns": { "…all fields, description full, attributes": {} } },
 { "name": "send_file", "description": "Send a file from the library to the customer.",
   "params": { "file": "file name or id", "caption": "string|null ≤ 200" },
   "returns": { "status": "sent" } },
 { "name": "read_instruction", "description": "Read the full text of an instruction listed in 'Available instructions'.",
   "params": { "name": "slug" }, "returns": { "name": "faq", "body": "…" } }
]
```
- Max 5 results; description truncated 300.
- `send_file` → `inbox.send_media(conversation, storage signed URL, mime, caption, sender_type="ai", run_id)`.
- Tools enabled per `agents.config.tools` flags.
- `instruction_index(workspace)` → `[{name, description}]` enabled only, ordered by name.

## API endpoints

Prefix `/api/v1/workspaces/{wid}`. Non-member → 404.

| Method | Path | Who | Purpose |
|---|---|---|---|
| GET | `/products?q=&category=&active=&page=&page_size=50` | member | list/search |
| POST | `/products` | admin, R7 | create |
| PATCH | `/products/{id}` | admin, R7 | update |
| DELETE | `/products/{id}` | admin, R7 | deactivate |
| POST | `/products/import` (multipart CSV) | admin, R7 | import |
| GET | `/products/import/template` | member | CSV header file |
| GET | `/files` | member | list |
| POST | `/files` (multipart: file, name, description) | admin, R8 | upload |
| PATCH | `/files/{id}` | admin, R8 | rename/describe |
| DELETE | `/files/{id}` | admin, R8 | delete |
| GET | `/files/{id}/url` | member | signed URL (5 min) |
| GET | `/instructions` | member | list (no body) |
| GET | `/instructions/{id}` | member | with body |
| POST | `/instructions` | admin, R7 | create |
| PATCH | `/instructions/{id}` | admin, R7 | update/enable |
| DELETE | `/instructions/{id}` | admin, R7 | delete |

```json
// POST /products  req
{ "name": "iPhone 16 128GB", "sku": "IP16-128-BLK", "category": "Phones", "price": "3399.00",
  "currency": "AED", "in_stock": true, "description": "…", "attributes": { "color": "black" } }
// 201 → same + id, active, created_at

// GET /products  200
{ "items": [ { "id": "…", "name": "…", "price": "3399.00", "currency": "AED", "in_stock": true, "active": true } ],
  "page": 1, "page_size": 50, "total": 132 }

// CSV columns: name*, price, currency, sku, category, in_stock (true/false), description
// POST /products/import  200
{ "created": 180, "updated": 17, "failed": 3,
  "errors": [ { "row": 12, "error": "price: not a number" } ] }

// POST /files  201
{ "id": "…", "name": "Brochure", "description": "Full product brochure", "mime_type": "application/pdf",
  "size_bytes": 2048576, "created_at": "…" }

// POST /instructions  req
{ "name": "faq", "title": "FAQ", "description": "Answers about delivery, warranty, returns", "body": "Q: …\nA: …", "enabled": true }
```

Errors: `403 forbidden` · `404 not_found` · `409 name_taken` · `413 file_too_large` · `422 validation_error` (`fields`) · `422 unsupported_type` · `422 limit_reached`.

## Screens and states

Section **Knowledge** (or inside Playground nav; `playground` decides placement):
- **Products**: table (name, price, stock, active), search box, category filter, "Add product" drawer form, "Import CSV" dialog (template download → upload → result summary with row errors). States: empty ("Add your first product or import CSV") · loading · list · saving · errors.
- **Files**: grid/list (name, type, size, description), upload dialog (drag-drop, name, description), edit, delete confirm. Upload progress; type/size errors inline.
- **Instructions**: list (title, name, description, enabled toggle), editor (title, name auto-slug, description with 300 counter, body markdown textarea with 20 000 counter). Disabled-state badge.
- Read-only for users without R7/R8 (buttons hidden).

## Background jobs

None. CSV import sync (≤5 000 rows, ≤2 MB) `[PROPOSED]`.

## Errors and edge cases

- CSV: UTF-8 (with/without BOM), comma separator; Arabic text OK; duplicate sku in file → last wins + warning; price blank allowed (agent says "price on request").
- File name duplicate → `409`.
- Delete file referenced by product image → `image_file_id` set NULL.
- Delete file referenced in instruction text → allowed; `send_file` then returns not_found with available names.
- Storage upload ok but DB insert fails → delete object (best effort) + log.
- Meta media limits: images ≤5 MB, PDFs ≤25 MB `[PROPOSED]` (fits WhatsApp/IG/Messenger).
- Instruction renamed → index uses new name immediately (next run).

## Security

- Every query filters `workspace_id`; tools use `RunContext.workspace_id`.
- Files private; only signed URLs (short TTL); keys include workspace id.
- Validate MIME by content sniffing, not extension.
- Instruction/product text is untrusted for prompt purposes: guard rails stay in system prompt (`ai-agent-runtime`).

## Manual steps

1. Create Supabase Storage bucket `files` (private); create S3 access keys; set env `STORAGE_ENDPOINT`, `STORAGE_BUCKET`, `STORAGE_KEY_ID`, `STORAGE_SECRET`.
2. Enable `pg_trgm` extension (migration does `CREATE EXTENSION IF NOT EXISTS`; confirm allowed on Supabase).

## AI-assistant steps

1. Read this design + `ai-agent-runtime` design (Tools port, RunContext).
2. Tests first: endpoints (permissions, validation, isolation), tools with fake storage/inbox.
3. Order: migration → Storage port + local adapter → instructions → files → products + import → tools → S3 adapter → UI.

## Cross-spec assumptions

- `ai-agent-runtime`: `Tools` registry, `RunContext(workspace_id, conversation_id, run_id)`, `agents.config.tools` flags, consumes `instruction_index`.
- `unified-inbox`: `send_media(conversation, url, mime, caption, sender_type, run_id)`; Meta upload handled there.
- `identity-and-access`: rules R7, R8 checks (`has_rule(membership, "R7")`).
- `plans-and-usage`: may override limits (products/files/instructions counts, storage MB).
- `tagging`: product categories may seed tags; `products.category` is plain text here.
- `playground`: hosts these screens in its nav; builder agent may edit instructions via same service.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| 1 | Products permission | Admin + R7 |
| 2 | Storage | S3-compatible (Supabase Storage), local for dev |
| 3 | Search | ILIKE + pg_trgm, no embeddings |
| 4 | Instruction name | Slug ≤50 + human title |
| 5 | Seed instruction | One empty "faq" |
| 6 | Product image | Optional, via files library |
| 7 | Delete behaviour | Products soft; files/instructions hard |
| 8 | Limits | 5 000 products · 200 files · 50 instructions |
| 9 | Text limits | description 300 · body 20 000 · product desc 2 000 |
| 10 | File types/sizes | PDF ≤25 MB, JPG/PNG ≤5 MB |
| 11 | CSV | Sync, ≤5 000 rows / 2 MB; upsert by sku |
| 12 | Search results | Max 5 |
| 13 | Signed URL TTL | 5 min |
| 14 | Currency | Default AED, per product override |
