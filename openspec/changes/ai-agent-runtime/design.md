# Design: ai-agent-runtime

> Docs: see [proposal](proposal.md). Format: `[CONFIRMED]` = docs/PM; `[PROPOSED]` = awaiting PM (all in Values to confirm).

## Decisions

- `[CONFIRMED]` One agent per business. Config in DB as JSONB; agent runs from it. Minimal control in code.
- `[CONFIRMED]` Agno behind `AgentRuntime`; LLM behind `LLM` port; provider/model per business in DB, not `.env`. Providers: OpenAI, DeepSeek via DeepInfra, Gemini.
- `[CONFIRMED]` Switches: account (admin), platform (admin), chat (assignee or admin; unassigned → claim first).
- `[CONFIRMED]` Active hours: business time windows; AI replies only inside.
- `[CONFIRMED]` Handover: AI decides; marker + reason in list; AI not switched off; handover injected into context; small talk OK, business decisions deferred.
- `[CONFIRMED]` Meta policy: business-only agent, path to human always, customer data never used to train models.
- `[PROPOSED]` D1: API routes scoped as `/api/v1/workspaces/{wid}/...` (uses identity `get_membership`).
- `[PROPOSED]` D2: API keys encrypted with Fernet; master key in env `LLM_KEY_ENCRYPTION_KEY` (only secret outside DB).
- `[PROPOSED]` D3: v1 uses **platform keys** (ours); per-business provider/model set by **platform admin**. Business-own key (BYO) column exists, UI later.
- `[PROPOSED]` D4: Instructions exposed as our own tools (`read_instruction`), not Agno `Skills` (Agno loader is filesystem-only; DB-backed is simpler via tool). Names + descriptions in system prompt.
- `[PROPOSED]` D5: Debounce 8 s: job scheduled `now+8s`; on run, if a newer inbound message exists → `superseded`.
- `[PROPOSED]` D6: Human manual reply in a chat auto-turns that chat's AI switch off (visible; can turn back on).
- `[PROPOSED]` D7: Reply in the customer's language (Arabic/English/other) unless config says otherwise.
- `[PROPOSED]` D8: History: last 30 messages of the conversation.
- `[PROPOSED]` D9: Agent `status`: `draft` | `live`. Only `live` replies. Playground publishes (sets `live`).
- `[PROPOSED]` D10: Handover stays open until a human clicks **Resolve**.

## Data model

All tables: `workspace_id uuid NOT NULL FK workspaces CASCADE`, UUID PK, `created_at`, `updated_at` (UTC).

```
agents          id · workspace_id UNIQUE · name text default 'Sales assistant'
                · status text ('draft'|'live') default 'draft' · config jsonb NOT NULL
                · config_version int default 1 · updated_by uuid NULL
llm_settings    id · workspace_id NULL UNIQUE (NULL = platform default; exactly 1 such row)
                · provider text ('openai'|'deepinfra'|'gemini') · model text
                · temperature numeric(3,2) default 0.4 · max_output_tokens int default 600
                · api_key_encrypted bytea NULL (NULL = platform key from platform default row / env-free)
                · updated_by uuid NULL
ai_switches     id · workspace_id · scope text ('account'|'platform'|'chat')
                · channel_type text NULL ('whatsapp'|'instagram'|'messenger'; scope=platform)
                · conversation_id uuid NULL (scope=chat; FK conversations CASCADE)
                · enabled bool NOT NULL · changed_by uuid NULL · reason text NULL ('manual'|'human_replied')
                UNIQUE(workspace_id, scope, channel_type, conversation_id) NULLS NOT DISTINCT
                (no row = enabled)
active_hours    id · workspace_id UNIQUE · enabled bool default false
                · timezone text default workspace tz ('Asia/Dubai')
                · windows jsonb  [{"days":[0..6],"start":"HH:MM","end":"HH:MM"}]  (0=Mon; end<start = overnight)
handovers       id · workspace_id · conversation_id FK · reason_code text · note text
                · created_by_run_id uuid NULL FK agent_runs · resolved_at NULL · resolved_by NULL
                partial UNIQUE(conversation_id) WHERE resolved_at IS NULL
agent_runs      id · workspace_id · conversation_id · trigger_message_id
                · status ('queued'|'running'|'replied'|'skipped'|'superseded'|'failed')
                · skip_reason text NULL · provider · model · input_tokens int · output_tokens int
                · latency_ms int · tool_calls jsonb · reply_message_ids uuid[] · error text NULL
                · config_version int · finished_at NULL
                INDEX(workspace_id, created_at), INDEX(conversation_id, created_at)
```

### `agents.config` JSON schema `[PROPOSED]`
```json
{
  "persona": { "name": "Sara", "tone": "friendly, professional" },
  "business_profile": "Al Noor Mobiles, Dubai Mall. Sells phones and accessories. Delivery across UAE.",
  "goal": "Qualify the lead, recommend products, move them to purchase.",
  "instructions_prompt": "Free text: playbook rules, what to send when, tone, do/don't.",
  "handover_guidance": "Hand over when the customer is ready to buy, asks for a discount over 5%, or complains.",
  "language": "auto",
  "reply_style": { "max_chars": 600, "emojis": "sparingly" },
  "tools": { "products": true, "files": true, "instructions": true }
}
```
Validation: Pydantic model; unknown keys rejected; strings ≤ 8 000 chars (`instructions_prompt` ≤ 20 000).

### Default config (on workspace create)
Persona "Assistant", empty profile, generic sales goal, default handover guidance ("customer ready to buy, asks for a human, complaint, question you can't answer from instructions"), `status=draft`.

## Ports

```
app/ports/llm.py            LLM: model_for(settings) -> runtime-specific model handle; count tokens via result
app/ports/agent_runtime.py  AgentRuntime.run(AgentInput) -> AgentResult
                            AgentInput(system_prompt, history[ChatTurn], tools[ToolSpec], model_settings)
                            AgentResult(reply_texts[str], tool_calls[...], input_tokens, output_tokens)
app/ports/tools.py          ToolSpec(name, description, params_schema, handler(ctx, **args)); registry per run
app/adapters/llm/agno_models.py      openai → OpenAIChat; deepinfra → OpenAILike(base_url DeepInfra); gemini → Gemini
app/adapters/agent_runtime/agno.py   builds agno.Agent per run (stateless; no Agno DB storage), tool_call_limit=5
app/adapters/agent_runtime/fake.py   scripted results for tests
```
- `[PROPOSED]` Agno storage not used: history comes from our `messages` table each run.

## Reply pipeline

Trigger: `unified-inbox` stores inbound message → calls `runtime.on_inbound(message)` → creates `agent_runs(status=queued)` + enqueues `agent.reply(run_id)` at `now + 8s`.

Job `agent.reply(run_id)`:
1. Load run; if a newer inbound message exists in conversation → `superseded`, stop.
2. Gates in order (first failure → `skipped` + reason):
   | # | Gate | skip_reason |
   |---|---|---|
   | 1 | agent `status=live` | `agent_not_live` |
   | 2 | account switch | `account_off` |
   | 3 | platform switch | `platform_off` |
   | 4 | chat switch | `chat_off` |
   | 5 | active hours | `outside_active_hours` |
   | 6 | channel reply window open (inbox provides `can_send_free_text`) | `window_closed` |
   | 7 | allowance (`plans-and-usage.check("ai_reply")`) | `allowance_exceeded` |
3. `running`; build context (below).
4. `AgentRuntime.run` with tools; timeout 60 s.
5. For each reply text → `inbox.send_message(conversation, text, sender_type="ai", run_id)`; tool side effects (files, handover) happen inside tools.
6. Save tokens, latency, tool_calls, `replied`; record usage event (`plans-and-usage`); SSE `agent_run.updated`.
7. Error → job retry (3 attempts, setup-foundation); final → `failed`, system note message (internal, not sent to customer).

### Context build
```
SYSTEM =
  [fixed guard rails, code constant]
    - You are the sales assistant of {business}. Only discuss this business, its products and services.
    - Decline general-purpose requests politely.
    - If asked sincerely whether you are a bot/human, say you are an AI assistant.
    - If the customer asks for a human, or per handover guidance, call `handover`.
    - Never invent prices, stock or policies; use tools.
  + persona, business_profile, goal, instructions_prompt, handover_guidance, reply_style, language
  + "Available instructions:" list of {name}: {description}   (agent-connectors)
  + customer: display name, channel, tags (tagging), local time
  + IF open handover: "HANDED OVER at {time}, reason {reason}. A human will take over. You may reply to small talk and acknowledgements. Do NOT answer prices, discounts, orders, bookings or commitments; say a team member will respond shortly."
HISTORY = last 30 messages (customer/ai/human; human messages labelled "team member"), oldest first
TOOLS  = read_instruction, search_products, get_product, send_file (agent-connectors) + handover (here)
```

### `handover` tool
```json
{ "name": "handover",
  "params": { "reason_code": "ready_to_buy|customer_requested_human|complaint|cannot_answer|other", "note": "string ≤ 300" } }
```
→ insert/append open handover; SSE `handover.created`; returns `"Handed over. Tell the customer a team member will reply."`

## API endpoints

Prefix `/api/v1/workspaces/{wid}`. Bearer auth; non-member → 404.

| Method | Path | Who | Purpose |
|---|---|---|---|
| GET | `/agent` | member | Agent status + config (read) |
| GET | `/ai-controls` | member | Account, platform switches + active hours |
| PUT | `/ai-controls/account` | admin | `{ "enabled": false }` |
| PUT | `/ai-controls/platforms/{channel_type}` | admin | `{ "enabled": false }` |
| PUT | `/conversations/{cid}/ai` | assignee or admin | `{ "enabled": false }` |
| PUT | `/ai-controls/active-hours` | admin | set windows |
| POST | `/conversations/{cid}/handover/resolve` | can reply in chat (R2 or admin) | resolve |
| GET | `/conversations/{cid}/agent-runs?limit=20` | admin | debug list |
| GET | `/api/v1/admin/workspaces/{wid}/llm-settings` | platform admin | read |
| PUT | `/api/v1/admin/workspaces/{wid}/llm-settings` | platform admin | set |

```json
// GET /ai-controls  200
{ "account": { "enabled": true },
  "platforms": { "whatsapp": { "enabled": true }, "instagram": { "enabled": false }, "messenger": { "enabled": true } },
  "active_hours": { "enabled": true, "timezone": "Asia/Dubai",
                    "windows": [ { "days": [0,1,2,3,4,5,6], "start": "18:00", "end": "09:00" } ] } }

// PUT /ai-controls/active-hours  req
{ "enabled": true, "timezone": "Asia/Dubai", "windows": [ { "days": [4,5], "start": "00:00", "end": "23:59" } ] }

// PUT /conversations/{cid}/ai  200
{ "conversation_id": "…", "ai_enabled": false, "changed_by": "…", "changed_at": "2026-12-21T10:00:00Z" }

// GET /agent  200
{ "id": "…", "status": "live", "config_version": 7, "config": { … }, "updated_at": "…" }

// PUT /admin/workspaces/{wid}/llm-settings  req
{ "provider": "deepinfra", "model": "deepseek-ai/DeepSeek-V3", "temperature": 0.4, "max_output_tokens": 600, "api_key": null }
// 200
{ "provider": "deepinfra", "model": "deepseek-ai/DeepSeek-V3", "temperature": 0.4, "max_output_tokens": 600, "has_api_key": false }
```

Effective chat AI state (for inbox UI): `ai_active = account && platform && chat && agent live`, plus `in_active_hours` flag. Exposed via `runtime.ai_state(conversation)` for `unified-inbox` list/detail payloads.

Errors:
| Status | `error` | When |
|---|---|---|
| 403 | `forbidden` | not admin |
| 403 | `not_assignee` | chat switch by non-assignee |
| 409 | `claim_required` | chat unassigned |
| 409 | `already_resolved` | resolve twice |
| 422 | `validation_error` | bad windows, unknown provider, bad config |
| 404 | `not_found` | other workspace / missing |

## Screens and states

- **Settings → AI** (admin): account switch; 3 platform switches (only connected channels enabled); active-hours editor (enable toggle, timezone, rows: days chips + start/end, overnight shown "→ next day"); save states: idle · saving · saved · field error.
- **Inbox list** (`unified-inbox` renders): handover badge "Handed over · {reason}"; AI-off icon per chat.
- **Chat header** (`unified-inbox` renders): AI toggle (disabled + tooltip "Claim this chat to change AI" when unassigned; hidden-disabled for non-assignee); handover banner with reason + note + "Resolve" button; "AI is typing…" optional `[PROPOSED]` skip in v1.
- **Chat timeline**: AI messages labelled "AI"; system notes ("AI couldn't reply", "AI turned off because you replied").
- **Platform admin → business → LLM** (`platform-admin` renders): provider select, model text, temperature, max tokens, key field (write-only).

## Background jobs

| Job | Trigger | Retry |
|---|---|---|
| `agent.reply(run_id)` | inbound message, delayed 8 s | 3 attempts, backoff 5/30/120 s |

## Errors and edge cases

- Customer message while a run is `running` → new run queued; on finish of old run, new run proceeds (sees AI reply in history).
- Media-only inbound (image/voice): passed as "[customer sent an image]" `[PROPOSED]` (no vision/transcription v1).
- Switch turned off while run `running`: check gates again right before send; if off → discard reply, `skipped` `switched_off_during_run`.
- Window closes during run (WhatsApp 24 h): inbox send fails → `failed` `window_closed`.
- LLM returns empty → no send; `skipped` `empty_reply`.
- Reply > `max_chars` → split into ≤2 messages at sentence boundary.
- Agent tool call loop > 5 → stop, send whatever reply exists, else `failed`.
- Platform default row missing → startup check fails loudly.
- Key decrypt fails → `failed` `llm_config_error`; platform admin alerted via log.
- Timezone change: windows interpreted in new tz immediately.
- Conversation deleted mid-run → run `failed` `conversation_missing`.

## Security

- Every query filtered by `workspace_id`; tools receive `RunContext(workspace_id, conversation_id)` and must filter by it.
- Keys encrypted at rest (Fernet); never logged, never returned; only platform admin can write.
- Prompt injection: guard rails are system-level; tools only read own-workspace data; no tool can change config or switches.
- No customer data sent to providers for training: use API tiers that don't train on data `[PROPOSED]` (OpenAI API default, Gemini paid tier, DeepInfra no-retention).
- Logs: no message bodies at INFO.

## Manual steps

1. Create OpenAI, DeepInfra, Gemini API keys (platform accounts); confirm no-training terms.
2. Generate `LLM_KEY_ENCRYPTION_KEY` (Fernet) per environment.
3. Seed platform default `llm_settings` row (provider/model `[PROPOSED]`: OpenAI `gpt-4.1-mini`).
4. Try one real conversation on a test WhatsApp number; check tone in Arabic + English.

## AI-assistant steps

1. Read this design, specs, `agent-connectors` design (tools), `unified-inbox` design (send_message, ai_state).
2. Tests first with `FakeAgentRuntime` + fake LLM; no real LLM in unit tests.
3. Order: migration → settings/crypto → switches + active hours (pure function `is_within(windows, tz, now)`) → pipeline job → handover → endpoints → Agno adapter → UI.
4. One opt-in integration test per provider (`-m live_llm`), skipped in CI.

## Cross-spec assumptions

- `unified-inbox`: owns `conversations`, `messages`; provides `send_message(conv, text, sender_type, run_id)`, `can_send_free_text(conv)`, assignment (`assigned_to`), calls `runtime.on_inbound(msg)`, renders badges/toggles; `messages.sender_type` includes `ai`, `system`.
- `agent-connectors`: provides tools `read_instruction`, `search_products`, `get_product`, `send_file` and `instruction_index(workspace)`.
- `playground`: edits `agents.config`, increments `config_version`, sets `status=live` (publish); may run agent with `dry_run=True` (no send).
- `tagging`: `contact_tags(contact)` for context; classifier is a separate job.
- `plans-and-usage`: `check(workspace, "ai_reply")`, `record_usage(workspace, "ai_reply", tokens)`.
- `identity-and-access`: `get_membership`, roles (admin), rule R2.
- `platform-admin`: UI for LLM settings; platform-admin auth.
- `meta-channel-connection`: channel types list per workspace (for platform switches).

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| 1 | Route scoping | `/api/v1/workspaces/{wid}/...` |
| 2 | Key encryption | Fernet, env master key |
| 3 | Who pays / sets LLM | Platform keys; platform admin sets per business |
| 4 | Instructions mechanism | Own `read_instruction` tool, not Agno Skills |
| 5 | Debounce | 8 s |
| 6 | Human reply → chat AI off | Yes, automatic |
| 7 | Reply language | Customer's language |
| 8 | History | Last 30 messages |
| 9 | Agent status | `draft`/`live`, publish via playground |
| 10 | Handover end | Manual Resolve |
| 11 | Config schema | As above |
| 12 | Default model | OpenAI `gpt-4.1-mini` |
| 13 | Temperature / max tokens | 0.4 / 600 |
| 14 | Max reply | 600 chars, split ≤2 |
| 15 | Tool call limit / timeout | 5 / 60 s |
| 16 | Retry backoff | 5/30/120 s |
| 17 | Media inbound | Text placeholder, no vision v1 |
| 18 | Reason codes | `ready_to_buy`, `customer_requested_human`, `complaint`, `cannot_answer`, `other` |
| 19 | Who resolves | Anyone who can reply (R2) or admin |
| 20 | Active hours storage | One row, windows JSON, overnight allowed |
| 21 | Agno storage | Not used; history from our DB |
| 22 | Typing indicator | Not in v1 |
| 23 | Run debug view | Admin only |
