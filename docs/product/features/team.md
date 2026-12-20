---
title: Team page
decision: mixed
dev: not-started
updated: 2026-12-21
---

# Team page

> Up: [Features](README.md) · Related: [Login](login.md), [Roles](../roles.md), [0010 email](../../decisions/0010-email-provider.md)

- `[CONFIRMED]` Admin invites: enter email → Invite → email via Brevo with a sign-in link.
- `[CONFIRMED]` Pending invites: **resend** and **cancel**. Invites expire after **7 days** (default).
- `[CONFIRMED]` Invite link opens a sign-in page with **"Sign in with Google" only**. No default password, no password creation.
- `[CONFIRMED]` Members list: **name, email, last active**.
- `[CONFIRMED]` Admin can **update member permissions** (R1–R9) and **remove members**.
- `[CONFIRMED]` Remove = **soft delete**: access revoked, record kept, removal can be reversed. No permanent delete for now.
- `[CONFIRMED]` Seat limit: **20 members**, temporary and **configurable**; final limit set later with pricing.
- `[OPEN]` Questions pending with the PM: invited Google email ≠ invited email; salesperson in several businesses; removed member's chats.
