---
title: Contacts
decision: confirmed
dev: not-started
updated: 2026-12-24
---

# Contacts

> Up: [Features](README.md) · Related: [Unified inbox](unified-inbox.md), [Campaigns](campaigns.md), [0007](../../decisions/0007-contact-identity.md)

- `[CONFIRMED]` Each channel conversation has its own contact; no linking across channels ([0007](../../decisions/0007-contact-identity.md)).
- `[CONFIRMED]` Contacts have custom fields (for example, birthday), which personalised campaigns use.
- `[CONFIRMED]` Contacts come **only from the channels** (people who message us via WhatsApp / Instagram / Messenger). **No CSV import** (removed 2026-12-23).
- `[CONFIRMED]` A **Create new contact** feature, to message someone new.
- `[CONFIRMED]` Each contact has **our own internal ID**; channel IDs (phone, BSUID, IG/Messenger IDs) are stored as fields, never used as the key.
- `[CONFIRMED]` Create new contact: **WhatsApp only**, name + phone + an opt-in checkbox, **one contact at a time**; the first message must be a template.
- `[CONFIRMED]` **Contacts page**: table (name, channel, phone, tags, last message), search by name or phone, filters by channel and tag, "+ New contact" button.
- `[CONFIRMED]` Clicking a contact opens **details on the right**: name, channel, phone, tags (add), birthday, custom fields (add), **Open chat** button. Phone is empty for Instagram and Messenger. Why: Meta doesn't share the number there.
- `[CONFIRMED]` **Custom fields**: only the admin creates, renames and deletes them (Settings → Contact fields); each field shows on every contact; salespeople only fill in values, so "+ add field" shows for the admin only. Birthday is built in. Why: otherwise the same field appears as "City", "city" and "Location".
- `[CONFIRMED]` Maximum **10** custom fields per business, not counting built-in ones like birthday; can be raised later. Why: more makes the contact panel too long to fill in.
- `[CONFIRMED]` **Delete contact**: hides the contact and its chat, doesn't erase them; both come back if the customer messages again; a confirm dialog explains this. Why: a mistake can be undone.
- `[CONFIRMED]` Who can delete: the admin, plus salespeople the admin gives a **"Delete contacts"** permission. `[PROPOSED]` Off by default, like "Edit offers" and "Edit knowledge".
