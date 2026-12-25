---
title: Platform admin
decision: confirmed
dev: in-progress
updated: 2026-12-24
---

# Platform admin

> Up: [Features](README.md) · Related: [Business signup](signup.md), [0004 pricing](../../decisions/0004-pricing-model.md)

- `[CONFIRMED]` A **basic admin panel for us** (Verde/Zorvv): see all businesses, see and change their plan, and block or unblock a business.
- `[CONFIRMED]` **Businesses page** (2026-12-24): searchable table with name, owner, members (5/20), status; per business: Change limits, Block / Unblock. Only the Verde/Zorvv team can open it.
- `[CONFIRMED]` **Change limits** for one business, e.g. 20 → 40 members ([plans](plans.md)).
- `[CONFIRMED]` **Block**: AI and campaigns stop; the team sees "Your account is blocked. Contact us."; nothing is deleted; Unblock brings everything back.
- `[CONFIRMED]` **No reading customer chats** from this panel. Why: they are the business's private data.
- `[CONFIRMED]` Two more columns: AI replies this month (AI use is unlimited in v1, so we pay for heavy use) and connected channels with a warning when one is disconnected.
