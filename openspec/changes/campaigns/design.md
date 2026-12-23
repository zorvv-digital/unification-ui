# Design: campaigns

> Docs: see [proposal](proposal.md). Shared conventions: [identity-and-access](../identity-and-access/design.md#shared-conventions-all-changes).

Behaviour = `[CONFIRMED]` in docs unless marked. Columns, codes, shapes = `[PROPOSED]` developer detail.

## Decisions

- `[CONFIRMED]` WhatsApp only; approved templates only. Why: Meta's rules; breaking them gets the business's number banned.
- `[CONFIRMED]` Sent only to contacts with "Agreed to offers" = Yes. Why: others block or report, and Meta limits the number.
- `[CONFIRMED]` Who: owner + `campaigns.manage` (R6). Birthday offer: owner only.
- `[CONFIRMED]` Cancel returns a scheduled campaign to draft. Why: work isn't lost.
- `[CONFIRMED]` Optional 1 image + 1 button per template. No calendar view. Why: simple.
- `[PROPOSED]` T1: recipients are fixed when sending starts, not when scheduled. Why: people who said STOP in between must not get it.
- `[PROPOSED]` T2: send in batches of 100 through the job queue, throttled per number. Why: survives restarts; respects Meta's rate limits.
- `[PROPOSED]` T3: over Meta's daily limit → the rest wait and continue when the limit frees up. Why: Meta rejects them otherwise.
- `[PROPOSED]` T4: each sent message also appears in the customer's chat, labelled "Campaign". Why: the team sees what the customer is replying to.

## Data model

```
templates   id · workspace_id · channel_account_id FK · name · language · body · variables jsonb · image_key NULL
            · button jsonb NULL · meta_template_id NULL · status ('draft'|'waiting'|'approved'|'rejected'|'paused')
            · rejection_reason NULL · created_by · created_at · updated_at · UNIQUE(channel_account_id, name, language)
campaigns   id · workspace_id · channel_account_id NULL · template_id NULL · name · audience jsonb ({"all":true}|{"tag_id":"…"})
            · status ('draft'|'scheduled'|'sending'|'stopped'|'sent') · scheduled_at NULL · started_at NULL · finished_at NULL
            · duplicated_from NULL · created_by · created_at
campaign_recipients  id · workspace_id · campaign_id FK · contact_id FK · message_id NULL
            · status ('pending'|'sent'|'delivered'|'read'|'failed'|'skipped') · replied_at NULL · error_code NULL · error_message NULL
            UNIQUE(campaign_id, contact_id)
birthday_offers  workspace_id PK · enabled bool DEFAULT false · template_id NULL · channel_account_id NULL · send_time time DEFAULT '10:00'
birthday_sends   workspace_id · contact_id · year int · message_id NULL · status · PK(contact_id, year)
```
- `variables`: `{"1": {"source": "name"|"birthday"|"field:<id>", "example": "Sara", "fallback": "there"}}`. Meta needs the example.
- `UNIQUE(campaign_id, contact_id)` and `PK(contact_id, year)`: nobody gets the same message twice, even after a crash.

## API endpoints

Base `/api/v1/workspaces/{wid}`. Owner or `campaigns.manage`, except birthday offer (owner).

| Method | Path | Notes |
|---|---|---|
| GET | `/templates?status=` | |
| POST | `/templates` `{channel_account_id, name, language, body, variables, image_key?, button?}` | draft |
| PATCH | `/templates/{id}` | draft or rejected only |
| POST | `/templates/{id}/submit` | "Send for approval"; also "Fix and resend" |
| GET | `/campaigns` | list with status + totals |
| POST, PATCH | `/campaigns[/{id}]` `{name?, channel_account_id?, template_id?, audience?}` | saved as draft at every step |
| GET | `/campaigns/audience-count?tag_id=` | `{contacts: 34, agreed: 21}` |
| POST | `/campaigns/{id}/test` `{contact_id}` | one person |
| POST | `/campaigns/{id}/send` `{scheduled_at: null \| ISO}` | now or scheduled |
| POST | `/campaigns/{id}/cancel` | scheduled → draft |
| POST | `/campaigns/{id}/stop` | sending → stopped |
| POST | `/campaigns/{id}/duplicate` | new draft |
| POST | `/campaigns/{id}/retry-failed` | failed people only |
| GET | `/campaigns/{id}` | totals `{sent, delivered, read, replied, failed}` |
| GET | `/campaigns/{id}/recipients?status=&cursor=` | with Meta's error text |
| GET, PUT | `/birthday-offer` `{enabled, template_id, channel_account_id, send_time}` | owner; includes `eligible_count` |

Errors: `409 not_editable`, `409 already_started`, `422 template_not_approved`, `422 empty_audience`, `422 past_time`, `409 channel_disconnected`, `502 meta_error`.

## Screens and states

- **`/campaigns`**: platform selector: WhatsApp active; Instagram and Messenger greyed out, hover: "Meta doesn't allow bulk messages on Instagram. You can reply to customers from the inbox." (Messenger: same text with its name).
- **Campaigns tab**: name, status, time, actions by status: Draft (Continue, Delete `[PROPOSED]`), Scheduled (Edit, Cancel), Sending (Stop), Sent/Stopped (Results, Duplicate, Retry failed).
- **New campaign**: 1 Message (approved templates only, preview) → 2 Send to (tag or all WhatsApp contacts; "34 contacts, 21 agreed") → 3 Test send → 4 Send now / Schedule (business timezone).
- **Results**: 5 numbers + people list with failure reason.
- **Templates tab**: status chip Waiting / Approved / Rejected + Meta's reason + "Fix and resend". Editor: text, insert name / birthday / custom field, 1 image, 1 button, live WhatsApp preview, "Send for approval".
- **Birthday offer tab** (owner): on/off, template, time (Dubai), preview, "42 customers have a birthday saved and agreed to offers".
- Empty: no WhatsApp → "Connect WhatsApp to send campaigns."; no approved template → "Create a template first. Meta must approve it before you can send."

| Action | Message |
|---|---|
| Send (confirm) | "Send to 21 people now? This can't be undone for messages already sent." |
| Scheduled | "Scheduled for 26 Dec, 10:00." |
| Cancel | "Campaign cancelled and saved as a draft." |
| Stop | "Stopped. 12 were sent, 9 were not." |
| Nobody agreed | "None of these 34 contacts agreed to receive offers, so nothing can be sent." |
| Rejected | "Meta rejected this template: {reason}. Fix it and send again." |

## Background jobs

| Job | Trigger | Does |
|---|---|---|
| `templates.submit` | Send for approval | posts to Meta; 3 tries |
| `campaigns.start(id)` | now, or at `scheduled_at` | fixes recipients (T1), queues batches |
| `campaigns.send_batch` | per 100 | sends only `pending` rows; checks status before each; retries only temporary Meta errors |
| `birthday.run` | every 15 min | businesses whose send time has passed today: sends to today's birthdays not in `birthday_sends` |

- Template status and message status come from Meta webhooks (`meta-channel-connection`, `unified-inbox`).

## Errors and edge cases

- Template paused by Meta before a scheduled send → campaign goes back to draft; person who scheduled it sees why.
- WhatsApp disconnected while sending → stopped with reason; Retry failed/remaining after reconnecting.
- Edit at the moment sending starts → `409 already_started`.
- Business blocked → sending stops ([platform-admin](../platform-admin/design.md)).
- Retry failed: skips people who said STOP since.
- Empty name → uses the fallback; no fallback → the template can't be submitted.
- Timezone changed after scheduling → the scheduled moment doesn't move.
- Birthday offer turned on after today's time → today's birthdays still get it that day.

## Security

- Every query filters `workspace_id`; tag, contact and template ids checked against the business. "Agreed" checked at send time on the server.

## Manual steps

1. Get one template approved on the test number; save the real webhook payloads as fixtures. 2. Real test send, English + Arabic.

## AI-assistant steps

1. Scenario tests first with a fake Meta sender and a frozen clock. 2. Order: migration → templates → campaigns → sending → results → birthday → web.

## Cross-spec assumptions

- `meta-channel-connection`: template API client, template status webhook, sender. `unified-inbox`: stores outbound messages, status updates, inbound event for "replied". `contacts`: `agreed_to_offers`, `birthday`, `fields`. `tagging`: `contact_tags`. `plans-and-usage`: `record_usage`.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| V1 | Several WhatsApp numbers connected | step 1 asks which number to send from; hidden with one number |
| V2 | "Replied" counts | first customer message within 72 h after the campaign |
| V3 | Template languages | English and Arabic |
| V4 | Birthday on 29 Feb | sent on 28 Feb in other years |
| V5 | Button types | open a link, call, or quick reply |
| V6 | Delete a draft campaign | yes, with a confirm |
