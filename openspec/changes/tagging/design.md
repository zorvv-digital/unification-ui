# Design: tagging

> Docs: [Tagging](../../../docs/product/features/tagging.md) · [Data model](../../../docs/architecture/data-model.md) · [Roles](../../../docs/product/roles.md)

`[CONFIRMED]` = from docs. `[PROPOSED]` = awaiting PM; all in Values to confirm.

## Decisions

- `[CONFIRMED]` Tags = product/category the customer wants (not lead stages).
- `[CONFIRMED]` Business writes plain-language description per tag; classifier uses it.
- `[CONFIRMED]` Defaults: 2–3 example categories (Electronics, Fashion, Home); removable.
- `[CONFIRMED]` Classifier after each new customer message; changes tags only when confident.
- `[PROPOSED]` T1: Tags attach to **contacts** (not conversations). Contacts are per channel (no linking, [0007](../../../docs/decisions/0007-contact-identity.md)), so contact ≈ chat.
- `[PROPOSED]` T2: Threshold 0.8 (per business setting, admin can change 0.5–0.95).
- `[PROPOSED]` T3: AI may add tags and remove **AI-added** tags; never touches user-added; never re-adds a tag a user removed (tombstone).
- `[PROPOSED]` T4: Debounce 20 s per contact (Procrastinate `queueing_lock` + `schedule_in`).
- `[PROPOSED]` T5: Input = tag list (id, name, description) + last 20 messages + current tags. Output strict JSON.
- `[PROPOSED]` T6: Business's own LLM provider; usage `source=classifier`; counts against AI allowance; if allowance used up → skip.
- `[PROPOSED]` T7: Auto-tagging switch per business (default on); independent of AI reply switches and active hours.
- `[PROPOSED]` T8: Tag management = owner/admin only; manual tag/untag on contacts = any member who can see the chat.
- `[PROPOSED]` T9: No backfill: new/edited tags apply to future customer messages only.
- `[PROPOSED]` T10: Max 50 tags/business; name 1–40; description ≤ 500; color from 8 presets.
- `[PROPOSED]` T11: Show "AI" badge on AI tags; hover shows reason.
- `[PROPOSED]` T12: Default tags created by a hook on business creation.

## Data model `[PROPOSED]`

```
tags
  id uuid PK · workspace_id FK · name text · description text · color text
  is_default bool · created_by FK users NULL · created_at · updated_at
  UNIQUE(workspace_id, lower(name))
contact_tags
  workspace_id FK · contact_id FK contacts CASCADE · tag_id FK tags CASCADE
  source ('ai'|'user') · confidence numeric(3,2) NULL · reason text NULL
  added_by FK users NULL · created_at
  PK(contact_id, tag_id) · INDEX(workspace_id, tag_id)
contact_tag_blocks          -- user removed; AI must not re-add
  workspace_id · contact_id · tag_id · removed_by FK users · created_at · PK(contact_id, tag_id)
classifier_runs
  id uuid PK · workspace_id · contact_id · conversation_id · last_message_id
  status ('applied'|'no_change'|'skipped'|'failed') · skip_reason text NULL
  model text · result jsonb · applied jsonb · tokens_in · tokens_out · error text NULL · created_at
  INDEX(workspace_id, contact_id, created_at)
tagging_settings
  workspace_id PK · auto_tagging_enabled bool default true · threshold numeric(3,2) default 0.80
```

## API endpoints

Base `/api/v1/workspaces/{wid}` `[PROPOSED]`.

| Method | Path | Body | 2xx | Who |
|---|---|---|---|---|
| GET | `/tags` | – | `{items:[{id,name,description,color,is_default,contact_count}]}` | member |
| POST | `/tags` | `{name, description, color}` | `201 tag` | admin |
| PATCH | `/tags/{id}` | any of name/description/color | `tag` | admin |
| DELETE | `/tags/{id}` | – | `204` | admin |
| GET | `/contacts/{cid}/tags` | – | `{items:[{tag_id,name,color,source,confidence,reason,created_at}]}` | member |
| POST | `/contacts/{cid}/tags` | `{tag_id}` | `201` | member |
| DELETE | `/contacts/{cid}/tags/{tag_id}` | – | `204` | member |
| GET | `/tagging/settings` | – | `{auto_tagging_enabled, threshold}` | admin |
| PATCH | `/tagging/settings` | same | settings | admin |
| GET | `/contacts/{cid}/classifier-runs?limit=10` | – | runs (debug) | admin |

Inbox filter: `unified-inbox` list accepts `tag_ids=uuid,uuid` (OR).

Errors `[PROPOSED]`: `401 unauthorized` · `403 forbidden` · `404 not_found` · `409 tag_exists` · `422 validation_error` · `422 tag_limit` (>50).

## Classifier

Prompt (system):
```
You tag a customer by what product or product category they want.
Tags: [{id, name, description}]
Current tags: [{id, source}]
Return JSON only:
{"add":[{"tag_id":"…","confidence":0.0-1.0,"reason":"…"}],
 "remove":[{"tag_id":"…","confidence":0.0-1.0,"reason":"…"}]}
Only use given tag ids. Empty lists if unsure.
```
Apply:
1. Drop ids not in business tags; drop adds blocked by `contact_tag_blocks`; drop removes of `source=user`.
2. Keep items with confidence ≥ threshold.
3. Tx: insert/delete `contact_tags`; save run.
4. If changed → SSE `contact.tags_changed {contact_id, tags}`.

Skip (status `skipped`): auto-tagging off · no tags defined · AI allowance used up · LLM not configured.

## Screens and states

- **`/settings/tags`**: table (color dot, name, description, contacts count, AI/Default badge), New/Edit dialog, delete confirm ("removes from N contacts"), auto-tagging switch + threshold slider. Empty state: "Add tags for the products you sell."
- **Inbox list**: tag chips (max 2 + "+N"); filter dropdown multi-select.
- **Chat side panel**: tags with AI badge + reason tooltip; add (combobox) / remove (x).
- Sales users: settings page read-only (no edit buttons).

## Background jobs

- `classify_contact(contact_id)`: queued by inbound-message hook; `queueing_lock=contact_id`, `schedule_in=20s`; retries 3 (backoff); timeout 30 s.
- `[PROPOSED]` Monthly: delete `classifier_runs` > 90 days.

## Errors and edge cases

- Tag deleted while job running → FK drop handled; ignore missing ids.
- Invalid JSON from model → one retry with "JSON only" reminder → else `failed`.
- Contact deleted → cascade.
- Arabic messages → same prompt; descriptions may be English.

## Security

- All queries filter `workspace_id`; `{wid}` vs membership.
- Model output never trusted: ids validated against business tags.
- Message text only sent to business's chosen LLM provider.

## Manual steps

- PM confirms default tag descriptions.
- Check classifier quality on 20 sample chats (EN + AR) before launch.

## AI-assistant steps

- Generate tests from scenarios (fake LLM returning fixed JSON).
- Generate `/settings/tags` page with shadcn table + dialog.

## Cross-spec assumptions

- `contacts`: owns `contacts`; contact belongs to one workspace.
- `unified-inbox`: emits inbound-message hook/event; list endpoint accepts `tag_ids`; SSE channel per workspace.
- `ai-agent-runtime`: `LLM` port `complete_json(workspace_id, messages, schema)` with business provider.
- `plans-and-usage`: `check_allowance`, `record_usage(source="classifier")`.
- `identity-and-access`: business-created hook for default tags; admin check.
- `campaigns`: audiences can filter by `contact_tags`.

## Values to confirm

| # | Value | Proposed |
|---|---|---|
| T1 | Tag target | contacts |
| T2 | Threshold | 0.8, admin-adjustable |
| T3 | AI removes tags | only AI-added; no re-add after user removal |
| T4 | Debounce | 20 s |
| T5 | Context | last 20 messages |
| T6 | LLM + usage | business provider; counted; skip when used up |
| T7 | Auto-tagging switch | per business, default on, ignores AI switches/hours |
| T8 | Who manages / applies | admin manages; any member tags |
| T9 | Backfill | none |
| T10 | Limits | 50 tags; name 40; desc 500; 8 colors |
| T11 | AI badge + reason | yes |
| T12 | Defaults hook | on business creation |
| T13 | Run log retention | 90 days |
