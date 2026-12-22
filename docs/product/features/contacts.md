---
title: Contacts
decision: confirmed
dev: not-started
updated: 2026-12-23
---

# Contacts

> Up: [Features](README.md) · Related: [Unified inbox](unified-inbox.md), [Campaigns](campaigns.md), [0007](../../decisions/0007-contact-identity.md)

- `[CONFIRMED]` Each channel conversation has its own contact; no linking across channels ([0007](../../decisions/0007-contact-identity.md)).
- `[CONFIRMED]` Contacts have custom fields (for example, birthday), which personalised campaigns use.
- `[CONFIRMED]` Contacts come **only from the channels** (people who message us via WhatsApp / Instagram / Messenger). **No CSV import** (removed 2026-12-23).
- `[CONFIRMED]` A **Create new contact** feature, to message someone new.
- `[CONFIRMED]` Each contact has **our own internal ID**; channel IDs (phone, BSUID, IG/Messenger IDs) are stored as fields, never used as the key.
- `[CONFIRMED]` Create new contact: **WhatsApp only**, name + phone + an opt-in checkbox, **one contact at a time**; the first message must be a template.
