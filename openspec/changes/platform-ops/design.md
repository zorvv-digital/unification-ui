# Design: platform-ops

> Docs: see [proposal](proposal.md). Shared conventions: [identity-and-access](../identity-and-access/design.md#shared-conventions-all-changes).

Behaviour = `[CONFIRMED]` in docs unless marked. Columns, codes, shapes = `[PROPOSED]` developer detail.

## Decisions

- `[CONFIRMED]` Four alerts only; none for messages the AI is handling. Why: too many alerts and people start ignoring them.
- `[CONFIRMED]` Standard Web Push from our own backend with our own keys. Why: free, no outside service.
- `[CONFIRMED]` One switch for all alerts, per device. Why: simple; the browser gives permission per device.
- `[CONFIRMED]` Ask with our own box before the browser's. Why: once refused in the browser, we can't ask again.

| Alert | Who gets it | Text |
|---|---|---|
| `handover` | assigned person; nobody assigned → everyone with `chats.reply` | "Sara needs a person" · "Reason: ready to buy" |
| `assigned` | the new assignee | "Ahmed assigned you a chat" · "Sara" |
| `customer_replied` | assigned person, when the AI is off for the chat | "Sara replied" · message start (V1) |
| `channel_disconnected` | admin | "WhatsApp is disconnected" · "Customers' messages aren't arriving." |

Title line above each: business name. Why: a person may be in several businesses.

## Data model

```
push_subscriptions  id · user_id FK · endpoint UNIQUE · p256dh · auth · device_label · created_at · last_success_at NULL
```
- Per user, not per business. Why: the device belongs to the person.
- Switch off = row deleted.

## API endpoints

| Method | Path | Notes |
|---|---|---|
| GET | `/api/v1/push/public-key` | |
| POST | `/api/v1/push/subscriptions` `{endpoint, keys, device_label}` | repeat → same row |
| DELETE | `/api/v1/push/subscriptions` `{endpoint}` | |
| POST | `/api/v1/push/test` `{endpoint}` | own device only; `409 device_not_registered` |

```python
notify(workspace_id, kind, recipients, data)   # called by other modules
```

Payload: `{"kind","business","title","body","url"}`; `url` = `/w/{wid}/inbox/{conversation_id}` or `/w/{wid}/channels`.

## Screens and states

- **After first login** (once per device): "Get alerts on this device? We'll tell you when a customer needs you." → Not now / Turn on.
- **My settings → Notifications**: "Alerts on this device" switch, "Send test alert".
- **iPhone, not on the Home Screen**: short guide: Share → Add to Home Screen → open the app from there.

| Case | Message |
|---|---|
| Turned on | "Alerts are on for this device." |
| Test sent | "Test alert sent. If you don't see it, check your device's notification settings." |
| Blocked in the browser | "Alerts are blocked in your browser. Allow notifications for this site, then try again." |
| Not supported | "This browser doesn't support alerts. Try Chrome, Edge or Safari." |

## Background jobs

- `push.send(subscription_id, payload)`: 3 tries on 5xx/timeout; `404/410` from the browser service → delete the row. Why: that device is gone.

## Errors and edge cases

- Three devices → three alerts.
- Person assigns a chat to themselves → no alert.
- Removed member or lost permission → checked when sending, not when queued.
- Disconnect reported twice → one alert per disconnect.
- Tap an alert of another business → that business opens.
- Logout → this device's row is deleted. Why: the next user of the device must not see alerts.

## Security

- Recipients are always active members of the event's business. Private key only in env.
- Endpoints are secrets: never logged or returned.

## Manual steps

1. Create a key pair per environment; set env. 2. Test on Android, desktop, iPhone Home Screen app.

## AI-assistant steps

1. Scenario tests first with `FakePushSender`. 2. Order: port → table + API → `notify` + job → service worker → web.

## Cross-spec assumptions

- `ai-agent-runtime` calls `notify("handover")`; `unified-inbox` calls `assigned` and `customer_replied`; `meta-channel-connection` calls `channel_disconnected`.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| V1 | Show the start of the customer's message on the alert | yes, first 100 characters; it is visible on a locked phone |
| V2 | Audit log, monitoring, Meta data deletion callback | discuss before writing a spec |
