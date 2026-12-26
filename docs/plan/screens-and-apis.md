---
title: "Milestone 1: screens and their APIs"
decision: mixed
dev: not-started
updated: 2026-12-26
---

# Milestone 1: screens and their APIs

> Up: [Plan](README.md) · Related: [Milestone 1 build plan](milestone-1.md), [The product explained](../product/explained.md), [User messages](../product/ux-messages.md)

- `[CONFIRMED]` (PM, 2026-12-25) One shared page for both sides: what each screen expects and what the backend gives. Why: no joining and rebuilding at the end.
- **Backend (Duet):** before writing an endpoint, find the screens that use it here. Return every field they need.
- **Screens (team):** before designing a screen, read its table here. Everything on the screen has a source; if something has none, it isn't in the plan.
- Exact fields and JSON examples: the "API endpoints" part of each feature's `design.md`, linked below. Exact texts: its "Screens and states" part.
- `[PROPOSED]` The way of working and the tables below.

## How both sides stay together

| Step | Who | What |
|---|---|---|
| 1. Agree the data first | Duet | Right after setup-foundation, one pull request, **"API contract"**: every milestone 1 endpoint exists with its real request and answer shapes, and returns example data. Nothing works behind it yet. |
| 2. Make the types | Duet | The web app's types are generated from the backend (`npm run gen:api`). One hook per call gives `data`, `loading`, `error`. The hooks per screen are listed in `apps/web/README.md`. |
| 3. Work at the same time | both | Team builds screens with the hooks and the example data. Duet replaces the example data with the real thing, feature by feature. The screen code doesn't change. |
| 4. Try it together, per feature | both | As soon as a feature's backend and screen both exist: open the screen on the real backend, run its part of the [test checklist](milestone-1-test.md). Not at the end of the milestone. |

**Rules**
1. Screens never call an address by hand and never invent a field. They use the hooks.
2. CI fails when the generated types don't match the backend. Why: a changed field is noticed the same day.
3. After claim, assign, release, converted, mark done, block, unblock, restore: the answer is the changed chat, business or person `[PROPOSED]`. The hooks load the lists again by themselves.
4. Permissions are a list of the keys that are on, everywhere. When a switch changes, send the whole new list `[PROPOSED]`.
5. A change to a request or answer: one pull request changes the design, this page, the backend, the types and the hooks. Its title starts with **"API change:"** and it names the screens it touches.
6. Something missing for a screen: write it in [open questions](../open-questions.md) and tell the other side. Don't work around it in the screen.
7. The backend decides, the screen shows. Permissions, limits and the reply window are always checked in the backend. The screen hides or switches off what isn't allowed.

## Look and feel

- `[CONFIRMED]` (PM, 2026-12-25) Take the design inspiration from the old demo in `archive/demo/`. Why: the PM likes its UI. New screens should feel like the same product.
- Take the look (layout, colours, spacing, how a chat feels), not the code or the data: the demo uses made-up data and another setup.
- Demo and this page differ? This page decides **what** is on a screen; the demo inspires **how** it looks. Example: the demo shows AI parts that milestone 1 hides.

| For | Look at |
|---|---|
| Inbox: chat list, chat, customer details, menu | both demos: `src/pages/UnifiedInbox.tsx`, `src/components/inbox/` |
| Filters and top bar | `saas-inbox`: `FilterBar.tsx`, `Header.tsx` |
| Chats that feel like each app | both: `src/pages/WhatsApp.tsx`, `Instagram.tsx`, `Messenger.tsx` |
| Emoji and file menu | `demo-unified-inbox`: `src/components/messaging/` |
| Colours | `saas-inbox`: `src/index.css` |
| Login, team, contacts, knowledge, admin | not in the demo: new designs in the same style |

See it running: in `archive/demo/saas-inbox` or `archive/demo/demo-unified-inbox`, run `npm install`, then `npm run dev`.

## Same on every screen

| What | How |
|---|---|
| Address | API: `/api/v1/workspaces/{wid}/…`; screen: `/w/{wid}/…`. `{wid}` = the business that is open |
| Who am I, which businesses, what may I do | `GET /me` → `user`, `workspaces[]` with `role`, `status`, `permissions[]` |
| Lists | `items`, `next_cursor`. `null` = no more. Load more when scrolling |
| Loading, empty, error | Every screen has all three. Empty texts are in the design |
| Error | `error` (code for the program), `message` (**show this text to the person**), `fields` (text per form field) |
| `401` | Login ended → `/login` |
| `403 forbidden` | Not allowed. Normally the button was already hidden |
| `403 limit_reached` | Show `message`; it holds the business's own number |
| `403 workspace_blocked` | Whole page: "Your account is blocked. Contact us." |
| `404` for a whole business | No longer a member → load `/me` again, open another business or `/signup/business` |
| Live updates | One open connection per business. An event holds only ids; the hooks load the changed data again by themselves |
| Phone and computer | Every screen works on both |

## Answers to likely questions

`[PROPOSED]` The PM can change any of these. Until then, build them like this.

| Question | Answer |
|---|---|
| What is in the main menu? | Inbox · Contacts · Knowledge · Settings. On a phone: a bar at the bottom. AI, campaigns, overview and channels come in later milestones: don't show them |
| What is in Settings? | Business · Team · Contact fields (admin only) and Quick replies (admin edits). A salesperson has nothing to change there in milestone 1, so they don't see Settings |
| Which permission switches are on the Team page? | Only those that do something in milestone 1: See chats from before they joined · Reply to customers · Assign a chat to someone else · See customer phone numbers · Export contacts · Edit knowledge · Edit offers · Delete contacts. The others appear with their feature |
| Empty inbox text? | Milestone 1: "No chats yet. They appear here when customers message you." There is no Channels page to point to yet |
| Dates and times? | In the business's timezone. Today: 14:32. Yesterday: "Yesterday". Older: 24 Dec 2026 |
| Money? | AED 3,199.00. No price: "–" |
| Arabic text? | The app is in English; text from customers can be Arabic. Use `dir="auto"` on every text a person typed |
| Dark mode? | No |
| Save button or automatic? | Forms: a Save button. Switches: saved at once, with a short message |
| Leaving a form with unsaved changes? | Ask: "Leave without saving?" |
| Deleting something without a text in the design (product, instruction, offer, quick reply)? | "Delete '<name>'? This can't be undone." → Cancel · Delete |
| Message types in a chat? | Image: small picture, click for large. PDF and other files: name + download. Voice: play button. Video: player. Sticker: picture. Location: link to the map, from `location.latitude`, `location.longitude`. Reaction: small emoji on the message; it arrives as its own message, the emoji in `text`, the message it belongs to in `reply_to.id`. Anything else: "This message type can't be shown" |
| "Open chat" on a contact who never wrote? | Hide the button when `conversation_id` is `null` |
| Birthday? | Day, month and year |

## Signup, login, team

Design: [identity-and-access](../../openspec/changes/identity-and-access/design.md)

| Screen | Shows ← from | Person does → call |
|---|---|---|
| `/signup` | form only | Google, or name + business + email + password + Terms → login service, then `POST /workspaces {name, accepted_terms}` → inbox |
| `/signup/business` | form only (new Google user) | business name + Terms → `POST /workspaces` |
| `/login` | form only | login service → `GET /me` → last-used business |
| `/forgot-password`, `/reset-password` | form only | login service |
| Top bar | business names ← `/me` `workspaces[]` | switch → `PUT /me/current-workspace`; log out (this device) |
| Banner "Verify your email" | ← `/me` `user.email_verified` is false | Resend → login service |
| `/w/{wid}/settings/business` (admin) | name, timezone ← `/me` | Save → `PATCH /workspaces/{wid}` |
| `/w/{wid}/settings/team` (admin) | "5 of 20" ← `seats`; people, last active, switches ← `members[]`; waiting invites ← `invites[]`, "Email not sent" ← `email_failed`; removed people ← `members[]` with `status: removed`. All from `GET /members` | Invite → `POST /invites`; Resend → `POST /invites/{id}/resend`; Cancel → `DELETE /invites/{id}`; switch a permission → `PATCH /members/{id}`; Remove (confirm shows `assigned_chats`) → `DELETE /members/{id}`; Restore → `POST /members/{id}/restore` |
| `/invite/{token}` | business name, email ← `GET /invites/{token}` | Google → `POST /invites/{token}/accept` → inbox |

"Login service" = a small set of functions Duet makes (sign up, log in, Google, reset, resend, log out). Screens don't know if the test login or the real one is behind it.

## Inbox

Design: [unified-inbox](../../openspec/changes/unified-inbox/design.md)

| Part of `/w/{wid}/inbox` | Shows ← from | Person does → call |
|---|---|---|
| Chat list | ← `GET /conversations`: `channel` icon, `contact.name`, `last_message`, `unread`, `assigned_to`, "Waiting 12 min" ← `waiting_since` (the screen counts the minutes) | open → `GET /conversations/{id}` + `POST …/read` |
| Filters, search | names for "assigned person" ← `GET /members/names` | same list call with `channel`, `assigned`, `unread`, `waiting`, `wa_closed`, `from`, `to`, `q` |
| Messages | ← `GET /conversations/{id}/messages`: side ← `direction` (`in` left, `out` right, `note` other colour, "Only your team sees this"); ticks ← `status`; quote ← `reply_to`; file ← `attachment` (`pending` = loading, `failed` = "Couldn't load file") | scroll up → `before=`; Retry (only `status: failed`, text ← `error.message`) → `POST /messages/{id}/retry` |
| Write box | on, off or template text ← `reply.state` and `reply.until`; off when `channel_status` is `disconnected` | Send → `POST /conversations/{id}/messages` with a new `client_id`; file → `POST /uploads` first, then send its `upload_id`; Note → `POST …/notes`; typing → `POST …/typing` |
| Unsent text | kept in the browser per person and chat | no call |
| Quick replies | ← `GET /quick-replies` | click → text goes in the write box; the person sends |
| Top of the chat | assigned person ← `assigned_to`; converted ← `converted` | Claim → `POST …/claim`; assign → `PUT …/assignee`; release → `DELETE …/assignee`; converted → `PUT …/converted`; Mark done → `POST …/waiting/done` |
| AI in the chat (milestone 3) | switch ← `ai.chat_switch`; warning triangle when it is on but `ai.effective` is false, with `ai.reason_text`; status line and team-only line ← `ai.reason_text`; banner ← `ai.handover` | switch → `PUT …/ai {enabled}`; Resolve → `POST …/handover/resolve`; "Reply with AI" → `POST …/ai-draft`, its `text` goes in the write box, the person sends |
| AI in the chat list (milestone 3) | handover marker ← `ai.handover.reason_text`; failed flag ← `ai.failed`; filters `handed_over`, `ai=on` or `off` | same list call |
| Admin banner "AI couldn't reply in 7 chats" (milestone 3) | ← `GET /ai-failures`: `count`; hide it at 0 | Retry → `POST /ai-failures/retry` → "Retrying 7 chats one by one." |
| Customer details (right) | ← `GET /contacts/{contact.id}` | as in Contacts below |
| `/w/{wid}/settings/quick-replies` (admin) | ← `GET /quick-replies` | `POST`, `PATCH`, `DELETE /quick-replies` |

- `reply.state`: `open` = write normally · `person_only` = Instagram/Messenger, day 2 to 7, a person can still write · `closed` = wait for the customer · `template_only` = WhatsApp after 24 hours.
- `ai` (milestone 3): what the AI does in this chat. Show `reason_text` as it is: it says why the AI doesn't reply. `effective` false while `chat_switch` is true = a higher switch is off. `failed` = a person must answer. `handover` = "This chat is handed over: `reason_text`. `message`"; `null` = not handed over. Only for the team, never for the customer.
- Messages with `sender.type` `ai` come from the AI. `system` is the away message.
- `tags` (milestone 3): the tags of the contact. Empty: show nothing, no empty space.
- `template_only` in milestone 1: show the text, not the "Choose template" button.
- Someone else took the chat first: `409 already_assigned` → "Ahmed just took this chat."
- "Reply with AI": only while `reply.state` is `open`. It takes some seconds; an error shows its `message`.
- Live events: `message.created`, `message.updated`, `conversation.updated`, `ai_controls.updated`, `tags.updated`.

## Contacts

Design: [contacts](../../openspec/changes/contacts/design.md)

| Screen | Shows ← from | Person does → call |
|---|---|---|
| `/w/{wid}/contacts` | table ← `GET /contacts`: `name`, `channel`, `phone`, `last_message_at` | search → `q`; filter → `channel`; Export (permission) → `GET /contacts/export.csv` |
| Details (right) | ← `GET /contacts/{id}`; names of the custom fields ← `GET /contact-fields` (the contact holds only `field id: value`) | edit → `PATCH /contacts/{id}`; Open chat → inbox with `conversation_id`; Delete (permission) → `DELETE /contacts/{id}` |
| New contact | form only | Save → `POST /contacts`; `409 contact_exists` holds the id → "Open" |
| `/w/{wid}/settings/contact-fields` (admin) | "3 of 10 used" ← `used`, `limit`; list ← `items[]` | `POST`, `PATCH`, `DELETE /contact-fields`; delete confirm shows `contacts_with_value` |

## Knowledge

Design: [agent-connectors](../../openspec/changes/agent-connectors/design.md). Everyone can look. Edit buttons only with the "Edit knowledge" permission (Offers: "Edit offers") or for the admin.

| Tab | Shows ← from | Person does → call |
|---|---|---|
| Products | ← `GET /products`: `image_url`, `name`, `price_aed`, `category`, `enabled` | add, edit, on/off, delete → `POST`, `PATCH`, `DELETE /products`; picture → `POST /products/{id}/image` |
| Import CSV | result ← `GET /products/imports/{id}`, asked again every 2 s while `running` | template → `GET /products/import-template.csv`; upload → `POST /products/import` |
| Files | ← `GET /files`: `name`, `mime`, `size_bytes`; open ← `url` | upload → `POST /files`; rename (Enter) → `PATCH /files/{id}`; delete → `DELETE /files/{id}` |
| Instructions | ← `GET /instructions`: `name`, `description`, `body` | `POST`, `PATCH`, `DELETE /instructions` |
| Offers | ← `GET /offers`: `title`, discount, dates, `status`, `enabled`; product names ← `GET /products` | `POST`, `PATCH`, `DELETE /offers` |

## AI controls (milestone 3)

Design: [ai-agent-runtime](../../openspec/changes/ai-agent-runtime/design.md#screens-and-states). Its texts are in the table there.

| Screen | Shows ← from | Person does → call |
|---|---|---|
| `/w/{wid}/settings/ai` (admin) | ← `GET /ai-controls`: `enabled`, `platforms`, `delay_min_s`, `delay_max_s`, `human_first_s`, `hours_enabled`, `hours[]`, `away_text`, `away_says_ai` | business switch and Save → `PATCH /ai-controls` with only what changed; a platform → `PUT /ai-controls/platforms/{platform} {enabled}` |

- `hours[]`: `days` (`mon` to `sun`), `start`, `end` as "09:00". An end that isn't later than the start = the next day. `PATCH` sends all rows.
- `away_text` may hold `{time}`: the time when the AI is back. In front of it we write "Hi! I'm the AI assistant." or, with `away_says_ai` off, "Hi!".
- Without an agent (every business has one from the start) switching on gives `409 agent_not_ready` → "Set up your agent in the Playground first."
- The address of the page and the milestone in the menu are `[PROPOSED]`.

## Playground (milestone 3)

Design: [playground](../../openspec/changes/playground/design.md#screens-and-states). Its texts are in the table there. For the admin and people with `agent.edit` in `/me` `permissions[]`; for others the menu item is hidden.

| Part of `/w/{wid}/playground` | Shows ← from | Person does → call |
|---|---|---|
| Chat | ← `GET /playground/messages`, newest first: side ← `role` (`customer` = the person); bubbles ← `texts[]`; cards ← `files[]` and `handover`; after a report ← `role: report` (what the person wrote) and `role: builder` with `update`; small "version 3" ← `version.number` | Send → `POST /playground/messages {text}` → the agent's answer; Report on an answer → `POST /playground/messages/{id}/report {feedback}`; Undo → revert to `update.undo_version_id`; New chat → `DELETE /playground/messages` |
| Versions | ← `GET /playground/versions`, newest first: `number`, `name`, `summary`, `created_at`, `created_by.name`, `saved`; "Live" ← `current` | Save this version → `POST /playground/versions/{id}/save {name?}`; Revert → `POST /playground/versions/{id}/revert` |

- Everyone has their own chat; the versions are the same for all.
- A new business has an agent from the start: version 1, with our own text. The AI stays off until the admin switches it on.
- The answer takes some seconds. On `502 agent_failed` show `message` and leave the text in the write box: nothing was kept.
- After a report show `summary`. `changed_sections` empty = nothing changed, and `summary` says why ("This can't be changed: …"). Show **Undo** only when `undo_version_id` isn't `null`: older changes are undone in Versions.
- `502 builder_failed`: nothing changed; show `message` and leave the feedback in the form.
- `handover` in the playground is only a card: "Here the AI would call your team: `reason_text`. `message`".

## Tags (milestone 3)

Design: [tagging](../../openspec/changes/tagging/design.md#screens-and-states). Its texts are in the table there.

| Screen | Shows ← from | Person does → call |
|---|---|---|
| `/w/{wid}/tags` | ← `GET /tags`: `items[]` with `name`, `description`, `color`, `contact_count`; "12 of 50" ← `used`, `limit`; switch ← `auto_tagging` | admin: `POST`, `PATCH`, `DELETE /tags`; switch → `PATCH /settings/tagging {auto_tagging}` |
| Tag chips in customer details, contacts table, chat and chat list | ← `tags[]` of the contact or chat: `name`, `color`, ✨ ← `ai` | + → `POST /contacts/{id}/tags {tag_id}`; × → `DELETE /contacts/{id}/tags/{tag_id}` |
| Filter by tag in contacts and inbox | ← `GET /tags` | same list calls with `tag_id` |

- `color` is one of `red`, `orange`, `yellow`, `green`, `teal`, `blue`, `purple`, `pink`. How each one looks is the design's choice.
- Everyone sees the tags page; only the admin sees New, Edit, Delete and the switch. Everyone may add and remove tags on a contact.
- Delete asks with `contact_count`: "Delete 'Phones'? It will be removed from 34 contacts."
- The AI adds tags about 20 seconds after the customer's last message; the chat then updates by itself (`conversation.updated`). It never adds one again that a person took off.
- Live event `tags.updated`: a tag of the business or the switch changed.

## Our own admin panel

Design: [platform-admin](../../openspec/changes/platform-admin/design.md). Only for people with `user.is_platform_admin`; others see "not found".

| Screen | Shows ← from | Person does → call |
|---|---|---|
| `/admin` | ← `GET /admin/workspaces`: `name`, `owner_email`, `members`, `ai_replies_this_month`, `channels`, `status` | search → `q`; Block / Unblock → `POST …/block`, `…/unblock` |
| Change limits | ← `GET /admin/workspaces/{id}/limits`: value + used | Save → `PUT` the same address |
