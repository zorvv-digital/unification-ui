# Design: unified-inbox

> Docs: see [proposal](proposal.md). Shared conventions: [identity-and-access](../identity-and-access/design.md#shared-conventions-all-changes).

Behaviour = `[CONFIRMED]` in docs unless marked. Columns, codes, shapes = `[PROPOSED]` developer detail. Admin = owner.

## Decisions

- `[CONFIRMED]` One inbox for three channels; each chat looks like its own platform. Contacts grouped by platform.
- `[CONFIRMED]` One assigned person per chat. Everyone sees all chats, except R1 off hides chats older than the person's account. Why: thousands of chats; assigning each by hand doesn't scale.
- `[CONFIRMED]` Reply window counts from the customer's last message; each new message restarts it. Why: Meta's rule; breaking it gets the business's account limited.
- `[CONFIRMED]` 24 h to 7 days on Instagram/Messenger: only a person, with Meta's Human Agent tag. Why: a late reply doesn't lose the customer; Meta says these must be sent manually. Needs App Review + business verification.
- `[CONFIRMED]` Waiting badge: time since the customer's oldest message without our reply. Mark done hides it; a new customer message restarts it.
- `[CONFIRMED]` Handover, AI switches and reasons are decided in `ai-agent-runtime`; this change only shows them. Why: one place decides, so list, chat and Settings never disagree.
- `[PROPOSED]` T1: one conversation per contact per connected account, never closed.
- `[PROPOSED]` T2: media copied to our storage by a job. Why: Meta's links expire.
- `[PROPOSED]` T3: unsent text kept in the browser (`localStorage`), key = user + chat. Why: simplest; nothing to sync.
- `[PROPOSED]` T4: live updates carry ids only; the web refetches. Why: permission checks stay in one place.
- `[PROPOSED]` T5: a Meta ad can open a longer first window; v1 always uses 24 h. Why: simple and always allowed.

## Data model

```
conversations  id uuid PK · workspace_id FK · channel_account_id FK · contact_id FK · channel
               · assigned_to FK memberships NULL · assigned_at NULL
               · last_message_at · last_message_preview (120) · last_message_direction · last_inbound_at NULL
               · waiting_since NULL · last_typing_at NULL · converted_at NULL · converted_by NULL
               · created_at (= first message)
               UNIQUE(channel_account_id, contact_id) · INDEX(workspace_id, last_message_at DESC)
messages       id · workspace_id · conversation_id FK · channel_account_id · direction ('in'|'out'|'note')
               · sender_type ('customer'|'person'|'ai'|'campaign'|'phone_app'|'system') · sender_id NULL
               · type ('text'|'image'|'video'|'audio'|'document'|'sticker'|'location'|'reaction'|'template'|'unsupported')
               · text NULL · payload jsonb · external_id NULL · reply_to_id FK messages NULL
               · status ('received'|'queued'|'sent'|'delivered'|'read'|'failed') · error_code NULL · client_id NULL
               · human_agent bool DEFAULT false · sent_at · created_at
               UNIQUE(channel_account_id, external_id) · UNIQUE(conversation_id, client_id) · INDEX(conversation_id, sent_at DESC) · trigram(text)
attachments    id · workspace_id · message_id FK NULL (uploaded, not sent yet) · uploaded_by NULL · mime · size_bytes · filename NULL · storage_key NULL · status ('pending'|'stored'|'failed')
conversation_reads  conversation_id · user_id · last_read_at · PK(conversation_id, user_id)
quick_replies  id · workspace_id · title (1–60) · body (1–1000) · created_at
```

- `waiting_since`: set by a customer message if empty; cleared by a person's or AI's reply, or Mark done. Notes and campaign messages don't clear it.
- Reply state is computed, never stored:

| Since `last_inbound_at` | WhatsApp | Instagram, Messenger |
|---|---|---|
| ≤ 24 h | `open` | `open` |
| 24 h – 7 days | `template_only` | `person_only` |
| > 7 days | `template_only` | `closed` |
| customer never wrote | `template_only` | not possible |

## API endpoints

Base `/api/v1/workspaces/{wid}`.

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/conversations?channel=&assigned=&unread=&waiting=&handed_over=&ai=on\|off&tag_id=&wa_closed=&from=&to=&q=&cursor=` | member | 50 per page, newest first |
| GET | `/conversations/{id}` | member | |
| GET | `/conversations/{id}/messages?before=` | member | 50 per page; signed media links |
| POST | `/conversations/{id}/read` | member | |
| POST | `/conversations/{id}/messages` `{type, text?, upload_id?, template_id?, variables?, reply_to_id?, client_id}` | `chats.reply` | `202` + the message, `status: "queued"`. Same `client_id` again → the first message, not a second one |
| POST | `/messages/{id}/retry` | `chats.reply` | failed ones only |
| POST | `/conversations/{id}/notes` `{text}` | member | never sent to the customer |
| POST | `/uploads` | `chats.reply` | images ≤ 5 MB, PDF ≤ 25 MB; `201 {upload_id, name, mime, size_bytes}` |
| POST | `/conversations/{id}/waiting/done` | `chats.reply` | |
| PUT | `/conversations/{id}/converted` `{converted}` | `chats.reply` | |
| POST | `/conversations/{id}/claim` | member | `409 already_assigned` |
| PUT | `/conversations/{id}/assignee` `{member_id}` | owner, `chats.assign_others` | |
| DELETE | `/conversations/{id}/assignee` | assignee, owner | |
| POST | `/conversations/{id}/typing` | `chats.reply` | tells the AI a person is typing |
| GET | `/quick-replies` | member | `{items:[{id,title,body}]}` |
| POST, PATCH, DELETE | `/quick-replies[/{id}]` | owner (V1) | |

```json
{ "id": "c1", "channel": "instagram", "channel_status": "connected", "contact": {"id": "k1", "name": "Sara", "phone": null},
  "last_message": {"text": "Is the blue one available?", "direction": "in", "at": "2026-12-22T10:00:00Z"},
  "unread": 1, "waiting_since": "2026-12-22T10:00:00Z", "assigned_to": {"id": "m2", "name": "Ahmed"},
  "converted": false, "tags": [],
  "reply": {"state": "person_only", "until": "2026-12-29T10:00:00Z"},
  "ai": {"chat_switch": true, "effective": false, "reason": "account_off",
         "reason_text": "AI is off for the whole business in Settings.", "failed": false, "handover": null} }
```

One message, in the list and in the `202` answer `[PROPOSED]`:

```json
{ "id": "x1", "conversation_id": "c1", "direction": "out", "sender": {"type": "person", "id": "m2", "name": "Ahmed"},
  "type": "image", "text": "This is the blue one", "reply_to": {"id": "x0", "text": "Is the blue one available?"},
  "attachment": {"name": "blue.jpg", "mime": "image/jpeg", "size_bytes": 48211, "status": "stored", "url": "https://…"},
  "status": "failed", "error": {"code": "channel_error", "message": "Not sent: Instagram didn't accept the image."},
  "location": null, "client_id": "b7…", "sent_at": "2026-12-22T10:05:00Z" }
```

- `reply_to`, `attachment`, `error`, `client_id`: `null` when there is none. `reply_to.text: null` → "Message not available".
- `location`: `{"latitude", "longitude"}` for the type `location`, else `null`. A `reaction` is its own message: emoji in `text`, target in `reply_to`. Why: the screen must show both and had no field for them.
- `client_id`: made by the browser. Why: a double click never sends twice, and the browser can match its own bubble to the saved one.
- `channel_status`: `connected` · `disconnected`. Why: the chat must show "Instagram is disconnected" and switch the text box off.
- `ai` comes from `ai-agent-runtime`; its chat switch, draft and Resolve endpoints live there.
- R4 off → phone masked. R1 off → chats created before `joined_at` give `404` and are not listed.

## Service for other modules

```
on_inbound(message)                      # calls contacts.on_customer_text, tagging.on_customer_message, ai.on_customer_message
send(conversation, content, sender_type) # AI, campaigns; AI allowed only in state 'open'
reply_state(conversation) -> state, until
last_person_activity(conversation)       # typing or reply; the AI's 10-minute wait uses it
unassign_all(member_id) -> int
count_unread(wid)
count_conversions(wid, start, end) · count_ai_replies(wid, start, end)
```

- `count_unread`: chats whose newest customer message nobody on the team has read. Open handovers are counted by `ai-agent-runtime`.

Live events: `message.created`, `message.updated`, `conversation.updated` (ids only; R1 applied per person).

## Screens and states

**`/w/{wid}/inbox`**: list · chat · contact panel (phone: one at a time).

- **List row**: channel icon, name, preview, time, unread, assignee, "Waiting 12 min", handover marker + reason, AI on/off icon.
- **Filters**: channel, assigned person, unread, waiting for our reply, handed over, AI on/off, tags, WhatsApp 24 hours closed, date; search by name or text.
- **Chat**: bubbles per platform, quote, ticks (sent, delivered, read), AI label, notes in another colour marked "Only your team sees this".
- **Header**: Claim / assign, AI switch, Mark as converted, Mark done.
- **Composer**: text, image/PDF, quick replies, note, "Reply with AI" (fills the text box; the person sends).

| State | Shown |
|---|---|
| `person_only` | "24 hours passed. The AI can't reply, but you can for 5 more days." |
| `closed` | "7 days passed. You can reply when Sara messages again." Text box off |
| `template_only` | "24 hours passed. WhatsApp allows only an approved template now." + "Choose template" |
| Handed over | "This chat is handed over: ready to buy. 'Wants 3 phones today.'" + **Resolve** |
| AI didn't reply | the reason from `ai-agent-runtime`, e.g. "AI didn't reply: a salesperson was replying." |
| Higher AI switch off | ⚠ next to the chat switch; hover: "AI is off for the whole business in Settings." |
| Chat not claimed | AI switch disabled: "Claim this chat to change AI." (admin: enabled) |
| Assigned to someone else | AI switch disabled: "Only Ahmed or an admin can change AI here." |
| Send failed | "Not sent: <cause>." + Retry |
| Channel disconnected | "Instagram is disconnected. Reconnect it in Channels." Text box off |
| Claim lost | "Ahmed just took this chat." |
| Empty | "No chats yet. Connect a channel to start." |

**`/w/{wid}/settings/quick-replies`**: list, add, edit, delete.

## Background jobs

| Job | Does | Retry |
|---|---|---|
| `inbox.process_event` | stored webhook → contact → chat → message or status → hooks | 3 |
| `inbox.download_media` | Meta file → storage | 3, then "Couldn't load file" |
| `inbox.send_message` | send through the channel port, save status | 3 on 5xx/429; policy errors fail at once |

## Errors and edge cases

- `409 window_closed`, `409 already_assigned`, `409 channel_disconnected`, `413 file_too_large`, `422 validation_error`.
- Same webhook twice → one message. `read` before `delivered` → stays `read`.
- Window ends while typing → the server decides at send; text stays in the box.
- Queued message is checked again just before sending. Why: the window may close in the queue.
- Quoted message deleted by the customer → "Message not available".
- Messages sent from the WhatsApp Business phone app → shown as "Phone"; count as a person's reply.
- Deleted contact messages again → chat returns with its history.
- Member removed → their chats become unassigned; AI switches unchanged.

## Security

- Every query filters `workspace_id`; R1 and R4 applied in the query layer and live events, not only in the UI.
- Private storage, signed links 15 min. File type checked by content. Message text never logged.
- `sender_type=ai` can never use the Human Agent tag (enforced in `send`).

## Manual steps

1. Private storage bucket `media`. 2. Meta App Review for Human Agent + business verification (Verde). 3. Real messages on all three channels; save payloads as fixtures.

## AI-assistant steps

1. Scenario tests first; fake channel sender, storage and clock. 2. Order: migration → incoming → read API → `reply_state` (pure function) → send → claim → web.

## Cross-spec assumptions

- `meta-channel-connection`: stores webhooks, enqueues `inbox.process_event`, gives `ChannelSender.send(…, human_agent)`.
- `ai-agent-runtime`: `ai_state(conversation)`, `count_open_handovers`, chat switch, draft, Resolve, handover data.
- `campaigns`: approved templates list + rendering. `contacts`: `resolve_contact`. `tagging`: tags.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| V1 | Who manages quick replies | admin only; everyone uses them |
| V2 | `[OPEN]` "Reply with AI" from 24 hours to 7 days on Instagram/Messenger | not decided; off until decided, because Meta's pages don't say whether an AI draft counts as manual |
| V3 | Replying in an unassigned chat | assigns it to the person who replied |
| V4 | Files people can send | text, image, PDF |
| V5 | Unread | per person |
| V6 | Blue ticks to the customer when we open a chat | not sent |
| V7 | "Mark as converted" can be undone | yes |
| V8 | Longer first window (up to 7 days) when the chat starts from a Meta ad | not used in v1 |
