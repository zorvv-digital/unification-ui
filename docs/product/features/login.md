---
title: Login
decision: confirmed
dev: not-started
updated: 2026-12-23
---

# Login

> Up: [Features](README.md) · Related: [Business signup](signup.md), [0008 auth and database](../../decisions/0008-auth-and-database.md), [0009 login and local development](../../decisions/0009-login-and-local-development.md)

- `[CONFIRMED]` Login uses the Google and email/password methods provided by Supabase Auth; the browser handles authentication.
- `[CONFIRMED]` After login, `GET /api/v1/me` returns `{ "user": ..., "workspaces": [...] }`.
- `[CONFIRMED]` Open the last-used business and provide a business switcher in the top bar; store usage in `memberships.last_used_at`.
- `[CONFIRMED]` Keep users logged in until they log out.
- `[CONFIRMED]` Password reset emails come from Supabase and return to `/reset-password`.
- `[CONFIRMED]` Salesperson login rules are decided on the Team page.
- `[CONFIRMED]` Log out signs out the **current device only**.
- `[CONFIRMED]` **One owner per business.** Multiple owners are out of scope (possible later).
- `[CONFIRMED]` Sales accounts: the admin enters the salesperson's email and clicks **Invite**; the salesperson gets an invitation email to join. Managed on the [Team page](team.md).
- `[CONFIRMED]` **Business settings** page, including the business **timezone**.
- `[CONFIRMED]` Supabase auth emails (verify, reset password) are sent **through Brevo**.
- `[CONFIRMED]` One person in several businesses = **one login + the business switcher**.
- `[CONFIRMED]` Business settings: **timezone + business name** (editable). Nothing more (keep it minimal).
