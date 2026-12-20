# Design: playground

> Docs: [Playground](../../../docs/product/features/playground.md) · [Playbook](../../../docs/product/features/playbook.md) · [AI agents](../../../docs/product/features/ai-agents.md) · [Handover](../../../docs/product/features/handover.md) · [Roles](../../../docs/product/roles.md)

`[CONFIRMED]` = from docs. `[PROPOSED]` = awaiting PM; all in Values to confirm.

## Decisions

- `[CONFIRMED]` One agent per business. Config in DB as JSONB; agent runs from it.
- `[CONFIRMED]` Builder agent analyses the business's chat and changes prompt/instructions.
- `[CONFIRMED]` Business tests agent behaviour in playground.
- `[CONFIRMED]` Playbook: stages, files to send per situation (`send_file` tool), generic sales rules toggled by admin.
- `[CONFIRMED]` R7 (default off for sales) gates editing agent/playbook/instructions.
- `[PROPOSED]` P1: Draft + published versions. Live replies = published only. Publish button.
- `[PROPOSED]` P2: Builder edits via 2 tools: `get_config()`, `apply_changes(patch)` (JSON merge patch, allowed paths only, schema-validated). Plus read tools `list_files()`, `list_instructions()`.
- `[PROPOSED]` P3: Builder does NOT create/edit instruction texts or upload files in v1; it tells the user to use the Instructions/Files pages (`agent-connectors`).
- `[PROPOSED]` P4: Builder + test chat use the business's own LLM provider (`ai-agent-runtime`); usage recorded with `source=playground`.
- `[PROPOSED]` P5: Request/response (no streaming) v1; UI shows typing state; 60 s timeout.
- `[PROPOSED]` P6: Playground owns config schema + `compile_prompt(config)`; runtime calls it.
- `[PROPOSED]` P7: AI does not reply to real customers until first Publish.
- `[PROPOSED]` P8: Generic sales-rule catalogue lives in code (key → text, default); config stores `{key, enabled}`. "Hand over when customer asks for a human" is locked on (Meta policy: path to human).
- `[PROPOSED]` P9: Builder chat history kept per business (one running thread, "Clear" button); test sessions kept 30 days.
- `[PROPOSED]` P10: Test chat defaults to `draft`; can switch to `published`; channel picker (whatsapp/instagram/messenger) only changes agent context.

## Config schema (`schema_version: 1`) `[PROPOSED]`

```json
{
  "schema_version": 1,
  "persona": { "name": "Sara", "tone": "friendly", "reply_in_customer_language": true },
  "business_info": "Al Noor Mobiles, Deira. Phones + accessories. Open 10–22.",
  "goal": "Turn enquiries into store visits or orders.",
  "playbook": {
    "stages": [
      { "id": "s1", "name": "Greet", "description": "Greet, ask what they need", "handover": false },
      { "id": "s2", "name": "Recommend", "description": "Suggest products from catalog", "handover": false },
      { "id": "s3", "name": "Ready to buy", "description": "Customer wants to order/pay", "handover": true }
    ],
    "sales_rules": [ { "key": "no_made_up_prices", "enabled": true } ],
    "file_rules": [ { "id": "f1", "file_id": "uuid", "when": "First reply to a new lead" } ]
  },
  "handover_notes": "Hand over for bulk orders over 10 units.",
  "extra_instructions": "Never discuss competitors."
}
```
- Limits: text fields ≤ 4000 chars; stages ≤ 10; file_rules ≤ 30.
- Builder-allowed paths: all above except `schema_version`.

### Sales-rule catalogue `[PROPOSED]`

| key | Text in prompt | Default |
|---|---|---|
| `human_on_request` | If the customer asks for a human, hand over. | on, locked |
| `no_made_up_prices` | Quote prices only from the product catalog. | on |
| `no_discount_promises` | Never offer discounts unless instructions allow. | on |
| `reply_in_customer_language` | Reply in the customer's language (Arabic/English). | on |
| `short_replies` | Keep replies short, like a chat. | on |
| `one_question_at_a_time` | Ask one question at a time. | on |
| `ask_name_early` | Ask the customer's name early. | off |
| `no_payment_details` | Never ask for card or bank details in chat. | on, locked |

## Data model `[PROPOSED]`

```
agent_config_versions
  id uuid PK · workspace_id FK · agent_id FK agents
  status text ('draft'|'published'|'archived')
  version_no int NULL (null for draft; 1,2,… for published/archived)
  config jsonb · revision int (draft optimistic lock, starts 1)
  created_by FK users · published_by FK users NULL · published_at NULL · created_at · updated_at
  UNIQUE(agent_id) WHERE status='draft' · UNIQUE(agent_id) WHERE status='published'
  UNIQUE(agent_id, version_no)
playground_sessions
  id uuid PK · workspace_id FK · agent_id FK · kind ('builder'|'test')
  target ('draft'|'published') NULL (test only) · channel ('whatsapp'|'instagram'|'messenger') NULL
  created_by FK users · created_at · cleared_at NULL
playground_messages
  id uuid PK · workspace_id FK · session_id FK CASCADE
  role ('user'|'assistant'|'tool') · content jsonb · tokens_in int · tokens_out int · created_at
  INDEX(session_id, created_at)
```
- Publish = tx: published→archived; draft→published, `version_no = max+1`.

## API endpoints

Base `/api/v1/workspaces/{wid}/playground` `[PROPOSED]`. Auth + membership; writes need owner/admin or R7.

| Method | Path | Body | 2xx |
|---|---|---|---|
| GET | `` | – | `{draft, published, versions_count}` |
| POST | `/builder/messages` | `{"content":"…"}` | `{reply, changes[], draft_revision}` |
| GET | `/builder/messages?before=` | – | `{items[], next}` |
| POST | `/builder/clear` | – | `204` |
| PATCH | `/draft` | `{draft_revision, patch}` | `{draft}` |
| DELETE | `/draft` | – | `204` |
| POST | `/publish` | `{draft_revision}` | `{published}` |
| GET | `/versions` | – | `{items:[{version_no, published_at, published_by}]}` |
| GET | `/versions/{n}` | – | `{version_no, config}` |
| POST | `/versions/{n}/restore` | – | `{draft}` |
| POST | `/test-sessions` | `{"target":"draft","channel":"whatsapp"}` | `{id, target, channel}` |
| POST | `/test-sessions/{id}/messages` | `{"content":"…"}` | `{replies[]}` |
| GET | `/sales-rules` | – | catalogue |

```json
// POST /builder/messages → 200
{ "reply": "Done. Tone is now friendly; Arabic replies when the customer writes Arabic.",
  "changes": [ { "path": "persona.tone", "from": "formal", "to": "friendly" } ],
  "draft_revision": 4 }
// POST /test-sessions/{id}/messages → 200
{ "replies": [
  { "type": "text", "text": "iPhone 16 128GB is AED 3,399." },
  { "type": "file", "file_id": "uuid", "name": "brochure.pdf" },
  { "type": "handover", "reason": "Customer ready to buy" } ],
  "usage": { "tokens_in": 812, "tokens_out": 64 } }
// draft object
{ "revision": 4, "config": { … }, "updated_at": "…", "differs_from_published": true }
```

Errors `[PROPOSED]`:
| Status | `error` | When |
|---|---|---|
| 401 | `unauthorized` | no/invalid token |
| 403 | `forbidden` | no R7 |
| 403 | `plan_limit` | AI allowance used up (`plans-and-usage`) |
| 404 | `not_found` | other business / missing |
| 409 | `nothing_to_publish` · `draft_changed` | see specs |
| 422 | `validation_error` · `unknown_file` | schema / foreign file |
| 429 | `rate_limited` | > 30 builder or test msgs/user/min |
| 502 | `llm_error` | provider failed/timeout; draft untouched |

## Logic

Builder turn:
1. Load/create builder session; load draft (create from published or default if none).
2. Run builder agent (`AgentRuntime`, builder system prompt + tools P2) with last 20 builder messages.
3. `apply_changes` → merge patch on draft copy → schema validate → save, `revision+1`; collect `changes`.
4. Store user + assistant messages; return.

Test turn:
1. Load config by `target` (draft fallback published).
2. Run sales agent via runtime with `SimulatedChannel` (records `send_file`, handover; never calls Meta).
3. Store messages, usage `source=playground`.

## Screens and states

**`/playground`** (desktop: 3 columns; mobile: tabs Builder · Test · Playbook)
- Top bar: "Draft — unpublished changes" badge · Publish · History · Discard.
- Builder chat: messages, change chips ("tone: formal → friendly"), typing state, Clear.
- Test chat: target toggle Draft/Published, channel picker, "New test", attachment + handover cards.
- Playbook panel: stages list (add/rename/reorder/handover toggle), sales rules toggles (locked shown disabled), file rules (file picker + "when" text, broken warning).
- States: no published yet ("AI is off until you publish") · loading · LLM error toast (retry) · 409 "Draft changed, reload" · read-only view for users without R7.

## Background jobs

- `[PROPOSED]` Daily: delete test sessions > 30 days.

## Errors and edge cases

- File deleted → file rule `broken` at read time (no FK cascade into JSON).
- Two editors → `revision` check; builder write on stale draft retries once on latest.
- LLM provider not configured → `422 llm_not_configured` with link to settings.
- Builder asked for out-of-scope things (code, unrelated chat) → declines politely.

## Security

- Every query filters `workspace_id`; `{wid}` checked against membership.
- Builder can change only allowed config paths; schema rejects unknown keys.
- Test chat uses `SimulatedChannel` by construction; no channel credentials loaded.
- Prompt text from business is data inside system prompt sections; locked rules always appended last.

## Manual steps

- PM writes builder system prompt v1 (review in PR).
- PM confirms sales-rule catalogue texts.

## AI-assistant steps

- Generate Pydantic model for config schema + JSON Schema export.
- Generate tests from each scenario before code.
- Build playground page from Screens section with shadcn/ui.

## Cross-spec assumptions

- `ai-agent-runtime`: owns `agents` (one row per business), `AgentRuntime`, `LLM` port, handover; reads published config via `agent_config_versions`; calls `compile_prompt`.
- `agent-connectors`: owns `files`, `instructions`, `products`; exposes list/search functions; deletes don't cascade into config.
- `plans-and-usage`: `record_usage(workspace_id, source, tokens)`, `check_allowance()`.
- `identity-and-access`: workspace-scoped routes `/workspaces/{wid}/…`, `get_membership`, permission check `has_rule(R7)`.

## Values to confirm

| # | Value | Proposed |
|---|---|---|
| P1 | Draft/published versions | yes |
| P2 | Builder tools | get_config, apply_changes, list_files, list_instructions |
| P3 | Builder writes instruction texts / files | no (v1) |
| P4 | LLM for builder/test | business's own provider; counted |
| P5 | Streaming | no; 60 s timeout |
| P6 | Owner of `compile_prompt` | playground |
| P7 | AI live before first publish | no |
| P8 | Sales-rule catalogue | table above |
| P9 | History retention | builder thread kept; tests 30 days |
| P10 | Test default target | draft |
| P11 | Config limits | 4000 chars, 10 stages, 30 file rules |
| P12 | Rate limit | 30 msgs/user/min |
| P13 | Builder context | last 20 messages |
| P14 | Route base | `/workspaces/{wid}/playground` |
