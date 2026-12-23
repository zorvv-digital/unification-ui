# Design: multi-business-overview (Overview dashboard)

> Docs: see [proposal](proposal.md). Shared conventions: [identity-and-access](../identity-and-access/design.md#shared-conventions-all-changes).

Behaviour = `[CONFIRMED]` in docs unless marked.

## Decisions

- `[CONFIRMED]` Four numbers + "Needs attention now"; no charts in v1. Why: simple.
- `[CONFIRMED]` Numbers cover the whole business, the same for everyone who can see the page.
- `[PROPOSED]` T1: counted live from each module's service, no cache. Why: small counts; always correct.

## Data model

No tables.

| Number | Counts | From |
|---|---|---|
| New leads | contacts whose first message is in the period | `contacts.count_new_leads` |
| Converted | chats marked "converted" in the period | `inbox.count_conversions` |
| AI replies | messages the AI sent to customers in the period | `inbox.count_ai_replies` |
| Handovers | times the AI passed a chat to a person in the period | `runtime.count_handovers` |
| Unread chats (now) | chats with unread customer messages | `inbox.count_unread` |
| Waiting for a person (now) | open handovers | `runtime.count_open_handovers` |

- Periods in the business timezone: Today = since 00:00; 7 / 30 days = today and the 6 / 29 days before.

## API endpoints

`GET /api/v1/workspaces/{wid}/overview?period=today|7d|30d` · owner or `dashboard.view`
```json
{ "period": "today", "new_leads": 24, "converted": 6, "ai_replies": 310, "handovers": 9,
  "now": { "unread_chats": 5, "waiting_for_person": 3 } }
```

## Screens and states

- **`/w/{wid}/overview`**: period selector, 4 tiles, "Needs attention now" with Open → `/inbox?unread=true` or `/inbox?handover=true`.
- Loading skeleton. Zero → "0". Nothing waiting → "All caught up." Error → "Couldn't load the numbers. Try again." + button.
- Without permission: not in the menu; direct link → "Ask your admin for access to the dashboard."
- The "now" part refreshes on inbox live events.

## Background jobs

None.

## Errors and edge cases

- Chat marked converted twice in the period → counted once.
- Hidden (deleted) contacts still count as leads. Why: they did message.
- Campaign and birthday messages are not AI replies.

## Security

- Permission checked on the server; every count filters `workspace_id`.

## Manual steps

None.

## AI-assistant steps

1. Scenario tests first on real Postgres with seeded rows. 2. Service → endpoint → page.

## Cross-spec assumptions

- Functions in the Data model table exist in their modules; inbox accepts `unread` and `handover` filters.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| V1 | First page after login | Inbox, not Overview |
