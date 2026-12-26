# Design: tagging

> Docs: see [proposal](proposal.md). Shared conventions: [identity-and-access](../identity-and-access/design.md#shared-conventions-all-changes).

Behaviour = `[CONFIRMED]` in docs unless marked. Columns, codes = `[PROPOSED]` developer detail.

## Decisions

- `[CONFIRMED]` Tags say what product/category the customer wants. Several per contact.
- `[CONFIRMED]` The AI only **adds** next to people's tags; never re-adds one a person removed. Why: people's corrections win.
- `[CONFIRMED]` Max 50 tags. Why: the AI reads the whole list each time; long lists are slower and less accurate.
- `[CONFIRMED]` LLM output via structured outputs with a JSON schema (0011).
- `[PROPOSED]` T1: confidence threshold 0.8, in config not UI. Why: tune it without confusing users.
- `[PROPOSED]` T2: wait 20 s after the last message, then classify once. Why: customers send several short messages; saves LLM cost.
- `[PROPOSED]` T3: input = tag list + last 20 messages.

## Data model

```
tags                id · workspace_id · name (1–40) · description (≤500) · color · created_at · UNIQUE(workspace_id, lower(name))
contact_tags        contact_id FK CASCADE · tag_id FK CASCADE · workspace_id · source ('ai'|'person') · added_by NULL · created_at · PK(contact_id, tag_id)
contact_tag_blocks  contact_id · tag_id · workspace_id · created_at · PK(contact_id, tag_id)   -- person removed it; AI must not re-add
workspaces          + auto_tagging bool DEFAULT true
```

## API endpoints

Base `/api/v1/workspaces/{wid}`.

| Method | Path | Who |
|---|---|---|
| GET | `/tags` → `{items:[{id,name,description,color,contact_count}], used, limit, auto_tagging}` `[PROPOSED]` | member |
| POST, PATCH, DELETE | `/tags[/{id}]` | owner |
| POST | `/contacts/{cid}/tags` `{tag_id}` → the contact `[PROPOSED]` | member |
| DELETE | `/contacts/{cid}/tags/{tag_id}` → the contact `[PROPOSED]` | member; writes a block |
| PATCH | `/settings/tagging` `{auto_tagging}` | owner |

LLM output schema: `{"add":[{"tag_id":"<enum of this business's ids>","confidence":0.0}]}`.

## Screens and states

- **`/tags`**: colour, name, description, count; New / Edit / Delete (admin); switch "AI adds tags automatically"; "12 of 50". Salespeople: read-only.
- **Contact panel / chat**: tag chips, ✨ on AI tags, + and ×.

| Action | Message |
|---|---|
| Delete (confirm) | "Delete 'Phones'? It will be removed from 34 contacts." |
| Name used | "You already have a tag named 'Phones'." |
| Limit | "You've reached 50 tags. Delete one to add another." |

## Background jobs

- `tagging.classify(contact_id)`: after a customer message, delay T2, one per contact at a time; 3 tries, then dropped silently (logged). Why: the next message tries again.

## Errors and edge cases

- Person adds a blocked tag by hand → block removed.
- Tag deleted while a job runs → ignored.
- Auto-tagging is separate from the AI reply switches: it works while AI replies are off.
- Default tags on a new business: Electronics, Fashion, Home; editable and removable.

## Security

- Every query filters `workspace_id`; returned tag ids are checked against the business.

## Manual steps

- Check quality on 20 sample chats (English + Arabic) before launch.

## AI-assistant steps

1. Scenario tests first with a fake LLM. 2. Order: migration → API → job → web.

## Cross-spec assumptions

- `unified-inbox` calls `tagging.on_customer_message`. `ai-agent-runtime` gives `llm.structured(schema, messages)` and usage recording.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| V1 | Default tags | Electronics, Fashion, Home |
| V2 | Colours | 8 presets, no free colour picker |
