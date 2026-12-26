---
title: Open questions
decision: open
updated: 2026-12-26
---

# Open questions

> Up: [Start here](README.md) · Related: [Decisions](decisions/README.md)

Unknowns and proposals waiting for the project owner. When one is answered, record it as `[CONFIRMED]` in the right doc and remove it from this list.

1. Meta connection: using the phone app and our app on one number is a must (`[CONFIRMED]`), very likely works in the UAE ([research](research/meta-platform.md)), but Meta has no official country list. Needs an early test with a real UAE number; Seven Sky will be asked for it ([tasks per company](plan/roadmap.md)).
2. Meta connection: which email address goes on the "Delete your data" page?
3. Unified inbox: on Instagram/Messenger between 24 hours and 7 days, is the "Reply with AI" draft button off too? ([inbox](product/features/unified-inbox.md)) The spec keeps it off until decided.
4. Audit log and error monitoring were never discussed, so they have no spec.
5. Contact details for "Contact us" messages (blocked account, limit reached).
6. Where the team keeps shared keys: which password manager? ([accounts and keys](process/accounts-and-keys.md))
7. Signup: the text of the Terms page, and who writes it. The checkbox needs something to link to.
8. Name and logo shown on the login page. "Unified Platform" is a working name.

## Small choices made while building milestone 1 `[PROPOSED]`

Built like this. The PM can change any of them.

| Feature | Question | Built as |
|---|---|---|
| [setup-foundation](../openspec/changes/setup-foundation/design.md) | Where the error of a failed job is kept; Procrastinate has no place for it | own table `job_errors` |
| [identity-and-access](../openspec/changes/identity-and-access/design.md) | Shape of `permissions` in the team list, invites and `PATCH /members/{id}` | a list of the keys that are on, as in `/me`; a change sends the whole list |
| [identity-and-access](../openspec/changes/identity-and-access/design.md) | The invite email's link: when it is made | by the email job, just before sending. Why: job data is stored and logged, and the token must never be |
| [identity-and-access](../openspec/changes/identity-and-access/design.md) | Accepting an invite after an email + password login | refused: `403 google_required`, "Continue with Google to join." The spec says Google only |
| [identity-and-access](../openspec/changes/identity-and-access/design.md) | Expired invites that nobody cancelled | don't hold a seat; stay in the list, so the admin can resend them |
| [identity-and-access](../openspec/changes/identity-and-access/design.md) | Restoring a person when the team is full | refused with the seats message, like an invite |
| [identity-and-access](../openspec/changes/identity-and-access/design.md) | Answer of "accept invite" | `{id, name, role}` of the business, so the app can open it |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) | The message had no field for a location or a reaction | new field `location`; a reaction is its own message with the emoji in `text` and its target in `reply_to` |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) | Answer of claim, assign, release, converted, mark done | the changed chat, so the screen is right at once |
| [platform-admin](../openspec/changes/platform-admin/design.md) | Channel warning in the list | a lost connection always; a channel that was disconnected on purpose only if no other of its kind is connected |
| [platform-admin](../openspec/changes/platform-admin/design.md) | A reply that a person queued just before the block | still leaves; replies of the AI and campaigns don't |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) | Deleted contact: hide the chat too | the chat has no `hidden_at` of its own; it is hidden while its contact is. Why: the two can never disagree |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) | Message that the customer deleted | we delete the text and the file; it stays in the chat as `unsupported` |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) | Reply that fails | "Waiting" comes back with the old time. Why: the customer still has no answer |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) | Reply that was cut off, or the platform gave no answer | never sent again by itself, because it may have arrived; the person decides with Retry |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) | Messages of one chat | leave one after the other, in order; a retry holds up the next ones |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) | Unread for someone who joined today | only messages from after they joined |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) | Error code for Retry on a message that didn't fail | `409 not_failed` |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) | Live updates | a removed person's stream closes at the next event, at the latest after 15 seconds |
| [contacts](../openspec/changes/contacts/design.md) | Hidden phone number (no "See customer phone numbers") | country and last 2 digits stay: `+971•••••••43` |
| [contacts](../openspec/changes/contacts/design.md) | Adding a number whose contact was deleted | brings that contact back, with the new name |
| [contacts](../openspec/changes/contacts/design.md) | Export: a name that starts with `=`, `+`, `-` or `@` | gets a `'` in front. Why: customers choose their own name, and Excel would run it as a formula |
| [contacts](../openspec/changes/contacts/design.md) | Longest value of a custom field | 500 characters |
| [agent-connectors](../openspec/changes/agent-connectors/design.md) | CSV import: an empty cell for a product that exists | keeps the old value; only filled cells change it |
| [agent-connectors](../openspec/changes/agent-connectors/design.md) | CSV import: biggest file | 10 MB |
| [agent-connectors](../openspec/changes/agent-connectors/design.md) | Two instructions with the same name | refused: "You already have an instruction with this name." |
| [agent-connectors](../openspec/changes/agent-connectors/design.md) | Offer for chosen products, when its last product is deleted | stays, for no product; it never becomes an offer for all |
| [agent-connectors](../openspec/changes/agent-connectors/design.md) | Shape of the files, instructions and offers lists | `items`, `next_cursor` like every list; they fit on one page, so `next_cursor` is always `null` |
| [platform-admin](../openspec/changes/platform-admin/design.md) | Shape of "value + used per key" | `{"members": {"used": 5, "limit": 20}, …}`, as in the businesses list |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | WhatsApp: phone or BSUID when we have both | both are sent; Meta then uses the phone. Why: Meta documents exactly this, and it also works when the phone is hidden |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Message that Meta didn't answer | never sent again by itself, also not by the 2 retries. Why: it may have arrived |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | File with a text on Instagram and Messenger | leaves as two messages, the file first. Why: Meta allows only one of them per message |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Files on Instagram and Messenger | Meta loads them from our signed link, so the storage must have a public address (Supabase has) |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Customer edits a WhatsApp message | the first text stays; the new text comes as an answer to it |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Shared post, reel or story | shown as its title and link |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Customer takes a reaction back | comes as a reaction without an emoji: show none |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Contact cards from customers | `unsupported`: the inbox has no type for them |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Instagram text longer than 1,000 bytes (about 500 Arabic letters) | Instagram refuses it: "Not sent". Splitting it isn't in the spec |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Webhook signature of Instagram | accepted with the Instagram app secret or the app secret. Why: we couldn't open Meta's page that says which one; both are ours |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Name of the job that reads a webhook: this spec says `meta.process_webhook_event`, unified-inbox says `inbox.process_event` | `inbox.process_event`, one job. Why: it was already there |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Names of Instagram and Messenger customers | asked from Meta at their first message. Why: the message holds only an id, and every chat would say "Unknown" |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Imported old chats | not unread and nobody "waits" in them. Why: otherwise the inbox starts with thousands |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Contact removed from the phone app | stays with us |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Contact whose name the team changed | the phone book never changes it back |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Our own reply that comes back from Instagram before Meta answered us | counts as ours, one bubble |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Error kept with a failed webhook | only the kind of error. Why: its text can quote a customer. The full error is in the log |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | WhatsApp account restricted by Meta | stays Connected; only a ban, a deletion or a lost connection turns it red. Why: a restriction can be partial |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | `instagram/start` answers with `302` in the spec | with `{"url"}`, and the web app opens it. Why: a browser that opens an address can't send the login |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Channels list: accounts that were disconnected | stay in the list with their status, so the page can offer Connect again |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Why a connection was lost | new fields `lost_reason` and `lost_at` in the list. Why: the page must say that the phone app wasn't opened, and had no field for it |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | PIN of a WhatsApp number | kept (encrypted) after disconnecting. Why: Meta asks for the same one when the number comes back |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Instagram connect link opened by someone else | whoever approves connects their account to the business that started it. The link works once, for 10 minutes. Safer: also check that it is the same browser |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Does Instagram list our app after connecting? | any app in its answer counts, because Meta's page doesn't show whose id it gives. Check it with a real account (task 12.1) |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Alert "channel disconnected" | only in the log until platform-ops builds alerts; it is raised once per lost connection |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Deleting a customer: stored webhooks | the ones that hold this customer are deleted too. Why: their messages are in there for 30 days |
| [meta-channel-connection](../openspec/changes/meta-channel-connection/design.md) | Deleting a customer: tags | nothing to do yet; tagging must add its table to the script when it builds it |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | **For Akshaj:** the list of handover reasons | the nine starting reasons, unchanged; [every sales moment and its reason](product/features/handover.md#the-reasons) |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | AI model for every business without its own | OpenAI `gpt-6.1-terra`, low reasoning effort. It reads images, uses tools and strict JSON; $1 per million tokens read, $5 written (OpenAI's price page, 2026-12-26). Not tried yet: no key |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | How the key gets into the database | a command for us on the server, `app.cli set-ai-model`; no screen |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Do Gemini and DeepInfra keep to strict JSON while they use tools? | sent as they document it. Their pages don't promise the combination for every model (Gemini: from version 3), so try a model with the test chats before a business uses it |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Customer details that the AI provider gets | name and custom fields; not the phone number, birthday or Instagram name. Why: the AI doesn't need them |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Tags in the prompt | their names, as "Interested in" |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Away message | a message of the `system`, not of the AI. Why: it is no answer, so the customer still shows as "Waiting" and it doesn't count as an AI reply |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Away message text | "Hi! I'm the AI assistant." or "Hi!" comes from the switch "Say it's an AI assistant"; the business writes the rest, `{time}` is the next start. More than a day away: "9:00 on Monday" |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Active hours: same start and end | the whole day. A range over midnight belongs to the day it starts |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Customer reacts with an emoji | starts no AI reply and stops none; the AI reads it with the next message |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Picture or voice note still loading | the AI waits for it, at most 5 minutes |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Files that the AI sends | the chat gets its own copy. Why: deleting the file in Knowledge must not empty old chats |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Retry | answers the newest customer message of each failed chat. Chat too old by then (24 hours): it stays marked, a person must act |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Reply that a safety check dropped at the last moment | no usage record, because no reply was sent. Its tokens are in `ai_runs` |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Model in the usage record | "provider/model" in the one field that usage has |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | New fields that the design didn't name | `handover.reason_text` (for people), reason code `person_active` ("AI is waiting: Ahmed was typing."), column `conversations.last_typing_by` for that name |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Alert "handover" | only in the log until platform-ops builds alerts |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Replies written at the same time | 10, changeable in config |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Limits in AI controls | every delay at most 1 hour, 50 time ranges, away message 300 characters |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Filter `ai=on`, `ai=off` | whether the AI really replies there (`ai.effective`), not only the switch of the chat |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Draft on Instagram/Messenger after 24 hours | `409 window_closed`, until V6 is decided |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Pictures and files in a draft | text only; the person adds files |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | AI replies failed for a contact that the team deleted | not counted and not retried, because nobody can open the chat |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) | Who may press Resolve and "Reply with AI" | everyone who may reply, also in a chat of someone else |
| [unified-inbox](../openspec/changes/unified-inbox/specs/inbox/ai-in-chat/spec.md) | Its text "AI didn't reply: a salesperson was replying." differs from the one in ai-agent-runtime | the newer one, with the name: "AI didn't reply: Ahmed replied." |
| [agent-connectors](../openspec/changes/agent-connectors/design.md) | Files in one AI reply | at most 3 |
| [playground](../openspec/changes/playground/design.md) | Name of the agent of a new business | "Noor", changeable in config |
| [playground](../openspec/changes/playground/design.md) | Agent of a business that existed before the playground | gets one too, as version 1, with the same sections as a new business |
| [playground](../openspec/changes/playground/design.md) | Channel in the playground | the agent thinks it writes on WhatsApp. Why: its prompt names a channel, and most customers are there |
| [playground](../openspec/changes/playground/design.md) | Handover in the playground | shows as a card, tells nobody, and stays open for the agent until "New chat". Why: the agent then behaves like in a real chat |
| [playground](../openspec/changes/playground/design.md) | Agent fails in the playground | neither the question nor an answer is kept, so "Try again" sends the same text once more |
| [playground](../openspec/changes/playground/design.md) | Revert | makes a new version with the old text and the summary "Back to version 5", so it can be undone too |
| [playground](../openspec/changes/playground/design.md) | Playground message shape | one entry per reply: `texts` (one or two), `files` and `handover` as cards, and the version that answered. Why: one Report button per reply |
| [playground](../openspec/changes/playground/design.md) | Two people report at once | nobody waits in a line: the one who finishes second is done again on the newest text. Why: same result, and it also covers a Revert in between |
| [playground](../openspec/changes/playground/design.md) | Undo | only for the newest change, as `undo_version_id`. Why: going back over an older one would also undo the changes after it |
| [playground](../openspec/changes/playground/design.md) | Another name for the agent | the builder writes it in the section `role`; the locked rules no longer hold the name, so the two can't disagree |
| [playground](../openspec/changes/playground/design.md) | Report changes nothing (locked rule, fact) | `200` with the reason in `summary` and no version, not an error |
| [playground](../openspec/changes/playground/design.md) | Longest feedback | 2,000 characters |
| [playground](../openspec/changes/playground/design.md) | Usage | one record per answer and one per report, kind `playground`; a report counts the tokens of both tries. A failed one isn't counted |
| [tagging](../openspec/changes/tagging/design.md) | Colours (V2 says 8 presets) | `red`, `orange`, `yellow`, `green`, `teal`, `blue`, `purple`, `pink`; the screens decide how each looks |
| [tagging](../openspec/changes/tagging/design.md) | Colour in the tags of a contact or chat | added, so a chip has its colour without a second call |
| [tagging](../openspec/changes/tagging/design.md) | Answer of `GET /tags` | `items` with `used`, `limit` and `auto_tagging`. Why: the tags page shows "12 of 50" and the switch |
| [tagging](../openspec/changes/tagging/design.md) | `contact_count` | contacts that the team can see; deleted ones don't count |
| [tagging](../openspec/changes/tagging/design.md) | Businesses that existed before tags | get no default tags; the spec gives them to new ones |
| [tagging](../openspec/changes/tagging/design.md) | Person adds a tag that the AI already added | it keeps its ✨ |
| [tagging](../openspec/changes/tagging/design.md) | Tags in the contacts export | in the column `tags`, with commas; the tag filter counts there too |
| [tagging](../openspec/changes/tagging/design.md) | The wait of 20 seconds (T2) | starts again with every message: each one plans a job, and only the job of the newest one asks the AI |
| [tagging](../openspec/changes/tagging/design.md) | Pictures and voice notes | the AI that adds tags reads text only; a picture counts as "sent a picture", with its caption |
| [tagging](../openspec/changes/tagging/design.md) | Emoji reactions, imported old chats, blocked businesses | start no tagging |
| [tagging](../openspec/changes/tagging/design.md) | Every tag is on the contact already, or was taken off by a person | the AI isn't asked. Why: nothing could change, so it only costs money |
| [tagging](../openspec/changes/tagging/design.md) | Switch turned off while the AI reads | its answer is dropped |
| [tagging](../openspec/changes/tagging/design.md) | Tagging and AI replies | share the ten places for AI work at the same time (`JOB_AI_CONCURRENCY`) |

## Small choices made while writing the specs `[PROPOSED]`

Developers can start with these; the PM can change any of them.

| Spec | Choice | Proposed |
|---|---|---|
| [Screens and APIs](plan/screens-and-apis.md#answers-to-likely-questions) | Menu, settings, permission switches shown, dates, money, delete texts, message types | as written there |
| [Screens and APIs](plan/screens-and-apis.md) | Fields added so each screen gets what it shows: team names for assigning, chats per person, contacts per field, message shape, channel status, list shape | as written in the designs |
| [agent-connectors](../openspec/changes/agent-connectors/design.md) V1 | CSV row with the name of an existing product | updates that product |
| [agent-connectors](../openspec/changes/agent-connectors/design.md) V2 | Images in the CSV | not in v1; added in the app |
| [agent-connectors](../openspec/changes/agent-connectors/design.md) V3 | "Edit knowledge" replaces R8 and the instructions part of R7 | yes (also in identity-and-access V1) |
| [agent-connectors](../openspec/changes/agent-connectors/design.md) V4 | Both offer dates required | start defaults to today, end required |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) V1 | Default reply delay / human-first time | 5–10 s / 1 min |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) V2 | "Reply with AI" button works when automatic AI is off | yes, a person asked for it |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) V3 | Retry speed | 10 chats per minute, changeable in config |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) V4 | Away message default text | "Hi! I'm the AI assistant. I can reply again at 9:00." |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) V5 | Debug log kept | 14 days |
| [ai-agent-runtime](../openspec/changes/ai-agent-runtime/design.md) V6 | "Reply with AI" between 24 h and 7 days on Instagram/Messenger | open, decided with Meta |
| [campaigns](../openspec/changes/campaigns/design.md) V1 | Several WhatsApp numbers connected | step 1 asks which number to send from; hidden with one number |
| [campaigns](../openspec/changes/campaigns/design.md) V2 | "Replied" counts | first customer message within 72 h after the campaign |
| [campaigns](../openspec/changes/campaigns/design.md) V3 | Template languages | English and Arabic |
| [campaigns](../openspec/changes/campaigns/design.md) V4 | Birthday on 29 Feb | sent on 28 Feb in other years |
| [campaigns](../openspec/changes/campaigns/design.md) V5 | Button types | open a link, call, or quick reply |
| [campaigns](../openspec/changes/campaigns/design.md) V6 | Delete a draft campaign | yes, with a confirm |
| [contacts](../openspec/changes/contacts/design.md) V1 | "Delete contacts" default for salespeople | off |
| [contacts](../openspec/changes/contacts/design.md) V2 | Arabic opt-out words next to STOP | also إيقاف |
| [contacts](../openspec/changes/contacts/design.md) V3 | Export file | CSV with the columns of the page + custom fields |
| [contacts](../openspec/changes/contacts/design.md) V4 | Custom field type in v1 | text only, keeps it simple |
| [identity-and-access](../openspec/changes/identity-and-access/design.md) V1 | R8 "upload files" and the "instructions" part of R7 overlap with the newer "Edit knowledge" | "Edit knowledge" replaces them; R7 keeps playground + playbook |
| [identity-and-access](../openspec/changes/identity-and-access/design.md) V2 | "Delete contacts" default | off |
| [identity-and-access](../openspec/changes/identity-and-access/design.md) V3 | Pending invites count as seats | yes, so 20 can't be exceeded when all accept |
| [identity-and-access](../openspec/changes/identity-and-access/design.md) V4 | Business created only after Terms ticked for Google signups too | yes |
| [multi-business-overview](../openspec/changes/multi-business-overview/design.md) V1 | First page after login | Inbox, not Overview |
| [platform-admin](../openspec/changes/platform-admin/design.md) V1 | Can the team of a blocked business still open old chats? | No: only the blocked message is shown |
| [platform-admin](../openspec/changes/platform-admin/design.md) V2 | Contact shown in "Contact us" | one support email or WhatsApp number, to be given by the PM |
| [platform-ops](../openspec/changes/platform-ops/design.md) V1 | Show the start of the customer's message on the alert | yes, first 100 characters; it is visible on a locked phone |
| [platform-ops](../openspec/changes/platform-ops/design.md) V2 | Audit log, monitoring | discuss before writing a spec |
| [playground](../openspec/changes/playground/design.md) V1 | Playground chat | each person has their own |
| [playground](../openspec/changes/playground/design.md) V2 | "Undo" next to an update | same as revert to the previous version |
| [tagging](../openspec/changes/tagging/design.md) V1 | Default tags | Electronics, Fashion, Home |
| [tagging](../openspec/changes/tagging/design.md) V2 | Colours | 8 presets, no free colour picker |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) V1 | Who manages quick replies | admin only; everyone uses them |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) V2 | `[OPEN]` "Reply with AI" from 24 hours to 7 days on Instagram/Messenger | not decided; off until decided, because Meta's pages don't say whether an AI draft counts as manual |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) V3 | Replying in an unassigned chat | assigns it to the person who replied |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) V4 | Files people can send | text, image, PDF |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) V5 | Unread | per person |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) V6 | Blue ticks to the customer when we open a chat | not sent |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) V7 | "Mark as converted" can be undone | yes |
| [unified-inbox](../openspec/changes/unified-inbox/design.md) V8 | Longer first window (up to 7 days) when the chat starts from a Meta ad | not used in v1 |
