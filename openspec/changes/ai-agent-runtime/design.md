# Design: ai-agent-runtime

> Docs: see [proposal](proposal.md). Shared conventions: [identity-and-access](../identity-and-access/design.md#shared-conventions-all-changes).

Behaviour = `[CONFIRMED]` in docs unless marked. Columns, codes, shapes = `[PROPOSED]` developer detail. Where [ai-switch-rules](../../../docs/research/ai-switch-rules.md) differs from the feature docs, the feature docs win.

## Decisions

- `[CONFIRMED]` One agent per business; config in DB as JSONB; Agno behind `AgentRuntime`; LLM behind `LLM`. We pay for the LLM.
- `[CONFIRMED]` Business AI switch **OFF** for a new business. Why: nobody's customers get an untested AI.
- `[CONFIRMED]` A human reply does **not** switch the AI off; the AI waits 10 minutes. Why: no forgotten switched-off chats.
- `[CONFIRMED]` Max 2 messages per reply, 300 characters each. Why: feels like a person chatting.
- `[CONFIRMED]` Every wait and retry runs in the job queue, never an in-process sleep. Why: survives restarts, respects LLM and Meta limits.
- `[CONFIRMED]` LLM JSON only through structured outputs with a schema (0011).
- `[CONFIRMED]` The prompt and the handover reasons are written by the developer of this feature (tasks 2.1, 2.2), not by the PM.
- `[PROPOSED]` T1: history = last 30 messages. Why: enough context, bounded cost.
- `[PROPOSED]` T2: Agno's own storage unused; history comes from `messages`. Why: one source of truth.
- `[PROPOSED]` T3: LLM keys encrypted with Fernet, master key in env.

## Reply rule

Message M arrives in chat C.

**Step 1, on arrival.** All of these open, else no reply + reason:

| # | Gate | Reason code | Shown in the chat |
|---|---|---|---|
| 1 | Business not blocked | `business_blocked` | "Your account is blocked. Contact us." |
| 2 | Channel connected | `channel_disconnected` | "Instagram is disconnected. Reconnect in Channels." |
| 3 | Agent has a prompt | `agent_not_ready` | "The AI agent isn't set up yet. Open the Playground." |
| 4 | Business switch ON | `account_off` | "AI is off for the whole business in Settings." |
| 5 | Platform switch ON | `platform_off` | "AI is off for all WhatsApp chats in Settings." |
| 6 | Chat switch ON | `chat_off` | "AI is off in this chat." |

**Step 2, wait** (job scheduled for `reply_at`):

```
reply_at = max( M.time + random(delay_min, delay_max),
                M.time + human_first,
                last_person_activity(C) + 10 min )      # typing or sending by a team member
```

**Step 3, at `reply_at`,** check in order:

| Check | Result |
|---|---|
| A newer customer message exists | `superseded`: the job of the newer message answers both |
| A person replied after M | `human_replied`: "AI didn't reply: Ahmed replied." |
| `last_person_activity + 10 min` is now later | reschedule; the chat shows "AI is waiting: Ahmed was typing" |
| Any gate 1–6 now closed | no reply + its reason |
| Outside active hours | `outside_active_hours`; away message (below) |
| Free text not allowed any more (24 h passed) | `window_closed`: "AI can't reply: 24 hours passed." |
| Voice note without a transcript | `voice_not_supported`: "AI can't listen to voice notes yet." |
| All open | run the agent |

**Step 4, just before sending:** re-check newer message, human reply, human activity and gates 1–6. Closed → drop the reply, show the reason. Why: no double answer, and OFF means off now.

- **No late replies**: turning anything ON never answers older messages; the AI starts with the next one.
- Switches are AND; each keeps only its own value. Turning the business switch ON doesn't change platforms or chats.
- Platform and chat switches start ON. Why: one switch (business) is enough to start.

### Away message
- Outside active hours, after step 3: sent **once** per customer, then silence until active hours start again. Why: no repeated identical messages.
- Text set by the business, with the next start time filled in. Setting "Say it's an AI assistant" on/off.
- Not sent when a person already replied (step 3 stops earlier).

## Data model

```
agents            workspace_id PK · name · sections jsonb · updated_at          -- sections edited by playground
llm_settings      workspace_id PK NULL-row = default · provider · model · params jsonb · api_key_encrypted NULL
ai_settings       workspace_id PK · enabled bool DEFAULT false · delay_min_s int DEFAULT 5 · delay_max_s int DEFAULT 10
                  · human_first_s int DEFAULT 60 · hours_enabled bool DEFAULT false · hours jsonb [{days,start,end}]
                  · away_text text · away_says_ai bool DEFAULT true · retry_per_minute int DEFAULT 10
ai_platform_switches  workspace_id · platform · enabled bool DEFAULT true · PK(workspace_id, platform)
conversations     + ai_enabled bool DEFAULT true · ai_reason text NULL · ai_reason_detail jsonb NULL · ai_failed_at NULL
                  · away_sent_at NULL
handovers         id · workspace_id · conversation_id · reason (enum) · message (≤300) · created_at · resolved_at NULL · resolved_by NULL
                  UNIQUE(conversation_id) WHERE resolved_at IS NULL
ai_runs           id · workspace_id · conversation_id · message_id · status ('waiting'|'running'|'replied'|'not_replied'|'failed')
                  · reason NULL · provider · model · tokens_in · tokens_out · latency_ms · created_at · INDEX(workspace_id, created_at)
ai_debug_log      id · run_id · payload jsonb (prompt, tools, timing) · created_at
```
- Timezone for hours = business timezone.
- `ai_debug_log` written only when env `AI_DEBUG_LOG=true`; daily cleanup. No UI. Why: for our developers only.

## API endpoints

Base `/api/v1/workspaces/{wid}`.

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/ai-controls` | member | all settings + switches |
| PATCH | `/ai-controls` | owner | business switch, delay, human-first, hours, away message |
| PUT | `/ai-controls/platforms/{platform}` `{enabled}` | owner | |
| PUT | `/conversations/{cid}/ai` `{enabled}` | assignee, owner | unassigned + salesperson → `409 claim_required`; owner needs no claim |
| POST | `/conversations/{cid}/ai-draft` | `chats.reply` | `{text}` for the composer; never sent by us |
| POST | `/conversations/{cid}/handover/resolve` | `chats.reply` | |
| GET | `/ai-failures` | owner | `{count}` |
| POST | `/ai-failures/retry` | owner | queues all failed chats |

```json
// inside every conversation item
"ai": { "chat_switch": true, "effective": false, "reason": "account_off",
        "reason_text": "AI is off for the whole business in Settings.", "failed": false,
        "handover": { "reason": "ready_to_buy", "message": "Wants 2 iPhones today", "at": "…" } }
```
- The API computes `ai`; the UI only shows it. Why: Settings, list and chat can never disagree.
- PUT sends the target value, not "toggle". Why: two people clicking at once stays harmless.

## Agent

```
app/ports/llm.py            LLM.structured(workspace_id, messages, schema) · LLM.model(workspace_id)
app/ports/agent_runtime.py  AgentRuntime.run(AgentInput) -> AgentResult(messages, handover?, tokens)
app/ports/speech.py         SpeechToText.transcribe(audio) -> str | None      -- v1 adapter returns None
app/adapters/agent_runtime/agno.py · fake.py
```
Prompt order: locked rules → editable sections → names + descriptions of instructions → contact, tags, business time → open handover → locked reminder.

| Behaviour | How enforced |
|---|---|
| Only the business's topic; related category advice allowed | locked rules |
| Can't be manipulated by customer text, images or files | locked rules; customer text marked as data; tools read only this business |
| Prices, products, offers only from tools; never because the customer says so | locked rules + tools |
| Customer's language | locked rules |
| Human name allowed; admits being an AI when sincerely asked | locked rules |
| Emojis sparingly | style section |
| Never asks for card, Emirates ID or passport numbers | locked rules |
| Never confirms an order → handover | locked rules |
| Max 2 × 300 characters | output schema + cut at a sentence end in code |

Output schema: `{"messages": ["≤300 chars"]}` with 1–2 items.

- Images: passed to a vision-capable model.
- Voice notes: port returns text → sent to the LLM marked as a voice message; returns nothing → no AI reply. Later: plug in a provider, no other change.

### Handover
- Tool `handover(reason, message)`, both required. Saves the handover, alerts the team (`platform-ops`), live update.
- At once when the customer asks for a person or is angry; when stuck, the AI first offers to connect them.
- Reasons ([how they were chosen](../../../docs/product/features/handover.md#the-reasons)): `ready_to_buy`, `asked_for_person`, `complaint`, `needs_approval`, `answer_not_found`, `after_sale`, `cannot_read_message`, `sensitive_or_abusive`, `other`.
- AI stays on. The open handover is in its context every turn: small talk and safe questions ("are you open now?") → answers; business decisions → "Our team will reply soon, please wait."
- Second handover while one is open → updates reason and message, new alert.

## Screens and states

- **Settings → AI controls** (admin): business switch; platform switches; reply delay from–to seconds (0 allowed); "Give the team time to reply first"; active hours rows (overnight allowed, "→ next day"); away message + "Say it's an AI assistant".
- **Chat header**: AI switch, status line with the reason, warning triangle when a higher switch is off (hover explains).
- **Chat**: "This chat is handed over: ready to buy. Wants 2 iPhones today." + **Resolve**; **Reply with AI** button fills the composer; team-only line when the AI didn't reply.
- **Inbox list**: handover marker with reason; failed flag.
- **Admin banner**: "AI couldn't reply in 7 chats. [Retry]".

| Action | Message |
|---|---|
| Business ON | "AI is on. It replies to new messages only. Platforms and chats that are off stay off." |
| Business OFF (confirm) | "Turn off AI for all chats? Customers get no AI replies until you turn it on." |
| Turn ON without a prompt | "Set up your agent in the Playground first." |
| Hours on, no rows | "Add at least one time range, or turn active hours off." |
| Unassigned chat switch | "Claim this chat to change AI." |
| Someone else's chat | "Only Ahmed or an admin can change AI here." |
| AI failed | "AI couldn't reply. Please reply to the customer." |
| Retry | "Retrying 7 chats one by one." |
| Draft failed | "Couldn't write a draft. Try again." |

## Background jobs

| Job | Does |
|---|---|
| `ai.reply(message_id)` | steps 3–4; LLM error → 3 tries, then failed flag |
| `ai.retry_failed(workspace_id)` | each failed chat one by one, max `retry_per_minute`; Why: LLM and Meta rate limits |
| `ai.cleanup_debug_log` | daily |

## Errors and edge cases

- Final failure: nothing sent to the customer; chat flagged. A person's reply or a successful AI reply clears the flag.
- Retry skips chats a person has answered since, and still checks every gate.
- Overnight hours 22:00–06:00 allowed; timezone change applies at once.
- Delay max < min → field error.
- Assignment change or member removal doesn't change the chat switch.
- Resolve doesn't switch the AI on; it only ends the handover.
- Empty agent reply → treated as a failure.
- Playground ignores switches and hours. Why: test while the AI is off.

## Security

- Every query and tool filters by the run's `workspace_id`; tools get it from code, never from the LLM.
- No tool can change settings or the prompt. Keys never logged or returned. No message text in normal logs.
- Provider plans that don't train on our data.

## Manual steps

1. LLM provider keys + a vision-capable default model (developer proposes). 2. Encryption key per environment. 3. Real test chat in English and Arabic.

## AI-assistant steps

1. Read docs above, especially prompt research. 2. Reply rule as a pure function with table tests first. 3. `FakeAgentRuntime` in all tests; live LLM tests opt-in. 4. Order: migration → settings → reply rule → job → Agno → handover → web.

## Cross-spec assumptions

- `unified-inbox`: calls `ai.on_customer_message(M)`; gives `send(chat, content, "ai")`, `reply_state(chat)`, `last_person_activity(chat)` (typing or sending), assignment, claim.
- Given to others: `ai_state(chat)`, `count_handovers(wid, start, end)`, `count_open_handovers(wid)` for the inbox and the Overview dashboard.
- `agent-connectors` registers its tools. `playground` edits `agents.sections`. `plans-and-usage`: `record_usage(kind="ai_reply", tokens)`. `platform-ops`: `notify("handover", …)`.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| V1 | Default reply delay / human-first time | 5–10 s / 1 min |
| V2 | "Reply with AI" button works when automatic AI is off | yes, a person asked for it |
| V3 | Retry speed | 10 chats per minute, changeable in config |
| V4 | Away message default text | "Hi! I'm the AI assistant. I can reply again at 9:00." |
| V5 | Debug log kept | 14 days |
| V6 | "Reply with AI" between 24 h and 7 days on Instagram/Messenger | open, decided with Meta |
