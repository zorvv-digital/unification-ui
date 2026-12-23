---
title: Campaigns
decision: confirmed
dev: not-started
updated: 2026-12-24
---

# Campaigns

> Up: [Features](README.md) · Related: [Meta compliance](../../integrations/meta/compliance.md)

- `[CONFIRMED]` Broadcasts: one template sent to many users at once.
- `[CONFIRMED]` Personalised, rule-based messages using contact data (for example, a birthday offer).
- `[CONFIRMED]` WhatsApp **templates are created in our app** and sent to Meta for approval from there.
- `[CONFIRMED]` The audience comes from our contacts; there are no imported contacts, since contact CSV import was dropped ([contacts](contacts.md)).
- `[CONFIRMED]` Scheduling, and a **test send** to one specific user before sending to everyone.
- `[CONFIRMED]` **WhatsApp only.** Meta's rules don't allow broadcasts on Instagram, and Messenger is very limited ([research](../../research/meta-platform.md#broadcast-rules-by-channel)).
- `[CONFIRMED]` For any platform added later, check its rules first. Allow bulk messages only if its rules allow them.
- `[CONFIRMED]` **New campaign page**, 4 steps: message (Meta-approved template) → send to (a tag, or all WhatsApp contacts, with a live count) → test send to one person → send now or schedule.
- `[CONFIRMED]` **Results** per campaign: sent, delivered, read, replied, failed.
- `[CONFIRMED]` Who can send: the admin, plus salespeople with the "Campaigns" permission (R6, off by default).
- `[CONFIRMED]` A scheduled campaign can be edited or cancelled until sending starts; once started, "Stop" halts only the messages not yet sent.
- `[CONFIRMED]` **Draft**: an unfinished campaign is saved and can be finished later.
- `[CONFIRMED]` **Cancel** returns a scheduled campaign to draft. Why: the work isn't lost.
- `[CONFIRMED]` **Duplicate** an old campaign to reuse it.
- `[CONFIRMED]` **Retry failed**: send again only to people who didn't get it.
- `[CONFIRMED]` No calendar view in v1. Why: keep it simple.
- `[CONFIRMED]` **"Agreed to offers"** (opt-in) yes/no on each WhatsApp contact; campaigns go **only to Yes**, and the page shows both counts ("34 contacts, 21 agreed"). Why: messaging people who didn't agree gets the number blocked, reported and limited by Meta.
- `[CONFIRMED]` Starts as **No** when someone first messages. Becomes Yes when the customer agrees in chat and a salesperson switches it on, or when a new contact is added with the "agreed" box ticked. Replying **STOP** sets it to No.
- `[CONFIRMED]` **Template first, then campaign**: write the template in our app with a live preview → "Send for approval" → Meta approves or rejects → only approved templates can be picked in a campaign. Why: Meta requires approval for bulk messages.
- `[CONFIRMED]` Name, birthday and custom fields fill in automatically per customer. Optional image and button, one of each in v1.
- `[CONFIRMED]` Templates page shows waiting / approved / rejected with Meta's reason, and "Fix and resend".
- `[CONFIRMED]` **One screen**: a single "Campaigns" menu with 3 tabs: Campaigns · Templates · Birthday offer. Instagram and Messenger appear greyed out with the reason on hover. Why: people see why it's unavailable, and a platform can be switched on in the same screen if Meta's rules change.
- `[CONFIRMED]` **Birthday offer** details: admin only sets it up, off by default; one approved template; sent once a year on the birthday at a set Dubai time (default 10:00); only to WhatsApp contacts with a birthday saved and "Agreed to offers" = Yes.
