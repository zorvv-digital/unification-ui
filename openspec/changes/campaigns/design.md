# Design: campaigns

> Docs: [Campaigns](../../../docs/product/features/campaigns.md) · [Compliance](../../../docs/integrations/meta/compliance.md) · [Research](../../../docs/research/meta-platform.md) · [unified-inbox](../unified-inbox/design.md) · [setup-foundation](../setup-foundation/design.md)

`[CONFIRMED]` = PM decided. `[PROPOSED]` = awaiting PM; all in Values to confirm.

## Decisions

- `[CONFIRMED]` WhatsApp only. Templates created in our app, submitted to Meta from there.
- `[CONFIRMED]` Broadcast, personalised rule (birthday), scheduling, test send to one user.
- `[CONFIRMED]` Audience may include imported contacts with opt-in. Marketing only to recorded opt-in.
- `[CONFIRMED]` Messaging limits per business portfolio. R6 = create and send campaigns.
- `[PROPOSED]` D1: template components v1: body (vars `{{1}}`…), optional text header, optional footer, up to 3 buttons (quick reply / URL / phone). No media header in v1.
- `[PROPOSED]` D2: categories offered: `marketing`, `utility`. Languages: `en`, `ar`.
- `[PROPOSED]` D3: approved templates not editable in v1; "Duplicate" to make a new one. Delete allowed (also deletes at Meta).
- `[PROPOSED]` D4: audience = one WA account + filters: all opted-in, tags (any of), import batch, custom field equals. Saved per campaign, resolved at send time.
- `[PROPOSED]` D5: variable sources: contact `name`, `phone`, custom field, or static text; each with fallback text.
- `[PROPOSED]` D6: opt-in required for every campaign send (marketing and utility). Contacts without phone skipped.
- `[PROPOSED]` D7: test send = pick an existing contact (must have phone); opt-in not required for test.
- `[PROPOSED]` D8: campaign messages written into the contact's inbox conversation as outbound, `sender_type=system`, labelled "Campaign".
- `[PROPOSED]` D9: "replied" = recipient's first inbound message within 72 h after send.
- `[PROPOSED]` D10: opt-out: reply exactly `STOP` / `إيقاف` (case-insensitive) or Meta marketing opt-out → contact opt-in removed; auto-confirm not sent.
- `[PROPOSED]` D11: throttle 20 msgs/s per WA account; read current messaging tier from Meta; send over-limit recipients in the next 24 h window.
- `[PROPOSED]` D12: stop campaign (`paused`) on template paused/disabled or quality-related error codes; admin can resume after fix.
- `[PROPOSED]` D13: rules v1 = birthday only (contact custom field `birthday`, date). Generic date rules later.
- `[PROPOSED]` D14: no cost estimate in UI v1; show recipient count only.

## Data model

```
templates   id uuid · workspace_id · channel_account_id FK (WA) · meta_template_id NULL
            · name (a-z0-9_, ≤512) · language ('en'|'ar') · category ('marketing'|'utility')
            · components jsonb · examples jsonb · variable_count int
            · status ('draft'|'pending'|'approved'|'rejected'|'paused'|'disabled')
            · rejection_reason NULL · created_by · created_at · updated_at
            UNIQUE(channel_account_id, name, language)
campaigns   id · workspace_id · channel_account_id · template_id
            · kind ('broadcast'|'birthday') · name · audience jsonb · variables jsonb
            · status ('draft'|'scheduled'|'sending'|'paused'|'completed'|'cancelled'|'failed')
            · scheduled_at NULL · started_at NULL · completed_at NULL
            · rule_time time NULL (birthday, business tz) · enabled bool (birthday)
            · totals jsonb cache · created_by · created_at · updated_at
campaign_recipients id · workspace_id · campaign_id · contact_id · message_id NULL (inbox messages)
            · run_date date (birthday dedupe; broadcast = send date)
            · status ('pending'|'sent'|'delivered'|'read'|'replied'|'failed'|'skipped')
            · skip_reason NULL · error_code NULL · error_message NULL · sent_at NULL
            UNIQUE(campaign_id, contact_id, run_date)
```
- Birthday dedupe: `UNIQUE(campaign_id, contact_id, year)` via `run_date` year → enforce with partial unique on `(campaign_id, contact_id, date_part('year', run_date))` `[PROPOSED]`.
- Recipient status updated from inbox message status changes (`message.updated`).

## API endpoints

Base `/api/v1/workspaces/{wid}`. Admin or R6 for writes; members with R6 or admin for reads `[PROPOSED]`.

### Templates
```json
// POST /templates
{ "channel_account_id": "ca1", "name": "eid_offer", "language": "en", "category": "marketing",
  "header": {"type": "text", "text": "Eid Offer"},
  "body": "Hi {{1}}, get 20% off all phones until {{2}}.",
  "examples": ["Ahmed", "30 Dec"],
  "footer": "Reply STOP to unsubscribe",
  "buttons": [{"type": "quick_reply", "text": "Interested"}] }
// 201
{ "id": "t1", "status": "pending", "meta_template_id": null }
```
- `GET /templates?status=approved&channel_account_id=` · `GET /templates/{id}` · `POST /templates/{id}/duplicate` · `DELETE /templates/{id}`.
- `POST /templates/sync` → re-pull statuses from Meta (manual refresh).

### Campaigns
```json
// POST /campaigns
{ "name": "Eid 2026", "channel_account_id": "ca1", "template_id": "t1",
  "audience": {"tag_ids": ["tg1"], "import_batch_id": null, "field": null},
  "variables": {"1": {"source": "contact.name", "fallback": "there"},
                "2": {"source": "static", "value": "30 Dec"}} }
// 201
{ "id": "cp1", "status": "draft", "audience_count": 85, "excluded": {"no_opt_in": 10, "no_phone": 5} }
```
| Method | Path | Body | Result |
|---|---|---|---|
| GET | `/campaigns?kind=&status=` | – | list with totals |
| GET | `/campaigns/{id}` | – | detail + totals |
| PATCH | `/campaigns/{id}` | fields (draft only) | 200 / 409 `not_editable` |
| POST | `/campaigns/audience-preview` | `{channel_account_id, audience}` | `{count, excluded, sample: [5 contacts]}` |
| POST | `/campaigns/{id}/test` | `{"contact_id"}` | `{message_id, status}` |
| POST | `/campaigns/{id}/send` | `{"scheduled_at": null \| ISO}` | 202 `sending` / `scheduled` |
| POST | `/campaigns/{id}/cancel` | – | `cancelled` (scheduled only) |
| POST | `/campaigns/{id}/resume` | – | paused → `sending` |
| GET | `/campaigns/{id}/recipients?status=&cursor=` | – | paged rows |
| PUT | `/birthday-rule` | `{channel_account_id, template_id, variables, rule_time: "09:00", enabled}` | the rule (one per business) |

`totals`:
```json
{ "recipients": 85, "sent": 85, "delivered": 80, "read": 40, "replied": 6, "failed": 5, "skipped": 0 }
```

### Errors
| Status | `error` |
|---|---|
| 403 | `permission_denied` |
| 404 | `not_found` |
| 409 | `template_exists`, `not_editable`, `already_sent` |
| 422 | `validation_error`, `template_not_approved`, `empty_audience`, `past_schedule` |
| 502 | `meta_error` (with Meta code/message) |

## Screens and states

- `/campaigns`: tabs Broadcasts · Templates · Birthday rule.
- Templates list: name, language, category, status chip (Pending/Approved/Rejected + reason), Duplicate/Delete. Create: form left, WhatsApp-style live preview right; variable examples required.
- Broadcast wizard: 1 Template → 2 Audience (filters, live count + excluded breakdown) → 3 Variables (mapping + preview with a sample contact) → 4 Test send → 5 Send now / Schedule. Over-limit warning on step 5.
- Campaign detail: status, progress bar while sending, totals cards, recipients table (filter by status), Cancel/Resume.
- Birthday rule: template, variables, time, enable switch, last 30 days sent count.
- Empty states: no WA connected ("Connect WhatsApp"), no approved templates.

## Background jobs

| Job | Trigger | Does | Retry |
|---|---|---|---|
| `submit_template` | template created | POST `/{waba_id}/message_templates`; save id | 3 |
| template status | webhook `message_template_status_update` via `meta-channel-connection` | update status; pause sending campaigns if paused/disabled | – |
| `run_campaign` | send now / scheduled_at (Procrastinate `schedule_at`) | resolve audience → insert recipients (`pending`/`skipped`) → enqueue batches | 3 |
| `send_campaign_batch` | per 100 recipients | render vars → send via `ChannelSender` (inbox message `sender_type=system`) → throttle 20/s → mark sent/failed | 3 per message on 5xx/429 |
| `birthday_rule_daily` | every 15 min | for businesses whose rule_time just passed today (biz tz), insert today's birthday recipients (dedupe), enqueue batch | 3 |
| reply tracker | inbound message (inbox) | if recipient sent ≤72 h → `replied` | – |

## Errors and edge cases

- Scheduled campaign but template becomes paused → `run_campaign` fails fast to `paused`.
- Contact deleted between schedule and send → `skipped` (`contact_deleted`).
- WA account disconnected → campaign `paused`, reason `channel_disconnected`.
- Duplicate contacts in audience → unique constraint per run.
- Worker restart mid-send → batches idempotent: only `pending` rows sent; row locked `FOR UPDATE SKIP LOCKED`.
- Meta error 131049 (marketing limit per user) → `failed`, not retried.
- Variable empty and no fallback → validation blocks send.
- Business tz change after scheduling → `scheduled_at` stored UTC; unchanged.

## Security

- `workspace_id` filter everywhere; audience tag/batch ids validated to the business.
- Opt-in checked at send time, not only at preview.
- R6 enforced server-side. Message bodies not logged.
- Every campaign send + template submit written to audit log (`platform-ops`).

## Manual steps

- Create one template from the app on the test WABA; wait for approval; verify webhook status update.
- Real test send to team phones (en + ar).
- Check current messaging tier of the test number in Meta Business Manager.

## AI-assistant steps

- Tests first per scenario; fake `ChannelSender` and fake Meta template API.
- Save real Meta template webhook payloads as fixtures.
- Keep the template renderer a pure function (tested with en/ar, RTL text, missing vars).

## Cross-spec assumptions

- `meta-channel-connection`: WA `channel_accounts` with `waba_id`; Graph client; template status webhook routed to us; messaging tier lookup.
- `contacts`: `opt_in` (status, source, at), `phone`, custom field `birthday` (date), tags (via `tagging`), CSV `import_batch_id`.
- `unified-inbox`: create outbound message in conversation + status updates; `send_message` path reused.
- `identity-and-access`: R6 in membership rules; business timezone on `workspaces`.
- `platform-ops`: audit log write.
- `plans-and-usage`: may cap campaign sends per plan (allowance check hook).

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| 1 | Template parts | body + text header + footer + ≤3 buttons; no media header |
| 2 | Categories / languages | marketing, utility / en, ar |
| 3 | Edit approved template | no; duplicate instead |
| 4 | Audience filters | all opted-in, tags, import batch, field equals |
| 5 | Variable sources | name, phone, custom field, static; fallback |
| 6 | Opt-in | required for every campaign send |
| 7 | Test recipient | existing contact with phone |
| 8 | Campaign msgs in inbox | yes, labelled "Campaign" |
| 9 | Replied window | 72 h |
| 10 | Opt-out keywords | STOP / إيقاف + Meta opt-out |
| 11 | Throttle | 20 msg/s per WA account |
| 12 | Over-limit | continue in next 24 h window |
| 13 | Auto-pause | template paused/disabled, quality errors |
| 14 | Rules v1 | birthday only |
| 15 | Cost estimate | none in v1 |
| 16 | Batch size | 100 |
| 17 | Birthday check interval | every 15 min |
| 18 | Retries | 3 |
| 19 | Reads | admin + R6 only |
