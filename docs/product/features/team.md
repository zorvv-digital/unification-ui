---
title: Team page
decision: mixed
dev: in-progress
updated: 2026-12-23
---

# Team page

> Up: [Features](README.md) · Related: [Login](login.md), [Roles](../roles.md), [0010 email](../../decisions/0010-email-provider.md)

- `[CONFIRMED]` Admin invites: enter email → Invite → email via Brevo with a sign-in link.
- `[CONFIRMED]` Pending invites: **resend** and **cancel**. Invites expire after **7 days** (default).
- `[CONFIRMED]` Invite link opens a sign-in page with **"Sign in with Google" only**. No default password, no password creation.
- `[CONFIRMED]` Members list: **name, email, last active**.
- `[CONFIRMED]` Admin can **update member permissions** (R1–R10) and **remove members**.
- `[CONFIRMED]` Remove = **soft delete**: access revoked, record kept, removal can be reversed. No permanent delete for now.
- `[CONFIRMED]` Seat limit: **20 members**, temporary and **configurable**; final limit set later with pricing.
- `[CONFIRMED]` Signing in with a Google account whose email ≠ the invited email is **blocked**, with a clear message naming both emails.
- `[CONFIRMED]` Removing a member: their chats become **unassigned**; the confirm dialog says so ("their N chats will become unassigned").
- `[CONFIRMED]` Restoring a member brings back their **permissions, not their chats**; the message says so.
- `[CONFIRMED]` **No decline button**: the invite expires after 7 days or the admin cancels it.
- `[CONFIRMED]` Every action shows a clear message ([UX rule](../ux-messages.md)).
