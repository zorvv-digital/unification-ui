---
title: Accounts and keys
decision: proposed
updated: 2026-12-25
---

# Accounts and keys

> Up: [Process](README.md) · Related: [Team: start here](../plan/team-start.md), [Login and database](../decisions/0008-auth-and-database.md), [Email](../decisions/0010-email-provider.md), [Meta setup](../integrations/meta/setup.md)

Task `02-1.1` in the sheet. Owner: **Ahmed** `[CONFIRMED]` (PM, 2026-12-25). The steps and names below are `[PROPOSED]`.

**Can work wait for this?** Yes. Duet and the screens use a test login and need no keys. The keys are for trying the real login. Most of this can be done in a phone's browser.

## I have a key. Now what?

1. Save it in the team's shared password manager, under the name in the tables below. `[OPEN]` Which one: the PM decides. Until then, keep it only in your own `apps/api/.env`.
2. Tell the PM: "the key for X is ready". **Don't send the key itself** in WhatsApp, email, a GitHub issue or an AI chat.
3. Each developer copies it from the password manager into the `.env` file on their own computer. `.env` never goes to GitHub.
4. Duet doesn't get any key in milestone 1.

**A key was shared by mistake?** Tell the PM at once, make a new key on the same page, delete the old one. Deleting the message isn't enough.

**Two kinds of settings**

| Kind | May people see it? | Where |
|---|---|---|
| Public (name starts with `NEXT_PUBLIC_`) | Yes, it is in the web page anyway | `apps/web/.env.local` |
| Secret | Never | `apps/api/.env` |

## 1. Supabase (login, database, files)

What it is: the service that keeps the passwords and the login, our development database, and uploaded files. One shared project for all developers.

1. Create a project named `unified-platform-dev`, with an account the PM can also open. Save the database password.
2. Authentication → email: minimum password length 8.
3. Authentication → URL settings: site `http://localhost:3000`; allowed redirect `http://localhost:3000/**`. The real web address is added later.
4. Storage: create a **private** bucket named `files`.
5. Copy:

| Copy this | Setting name | Kind |
|---|---|---|
| Project URL | `NEXT_PUBLIC_SUPABASE_URL` and `SUPABASE_URL` | public |
| Publishable key | `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | public |
| Secret key | `SUPABASE_SECRET_KEY` | **secret** |
| Database connection string | `DATABASE_URL` | **secret** |
| Storage, S3 access: address, region, key id, secret | `S3_ENDPOINT`, `S3_REGION`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | **secret** |
| Bucket name | `S3_BUCKET` = `files` | |

## 2. Google login

What it is: makes the "Continue with Google" button work.

1. In Google Cloud, create a project. Fill in the consent screen: type "External", app name, support email. Ask the PM for the name and email to show.
2. Add the team's Gmail addresses as test users. Only they can log in while the app is in testing.
3. Create an OAuth client of type "Web application". Redirect address: the callback address shown on Supabase's Google page (`https://<project>.supabase.co/auth/v1/callback`).
4. Paste the client ID and client secret into **Supabase** → Authentication → Google, and switch it on. They go nowhere else, not in `.env`.

## 3. Brevo (emails)

What it is: sends invitations, "reset password" and "verify your email". **We already have an account**: ask the PM for access, don't make a new one.

1. Add and verify the sender address or domain. A domain needs DNS records: ask the PM who manages it.
2. Create an **API key** → `BREVO_API_KEY` (**secret**). Our backend uses it for invitations. Sender → `EMAIL_FROM`.
3. Create an **SMTP key** (a different key). Paste it into **Supabase** → Authentication → email SMTP settings. Supabase uses it for reset and verify emails. Not in `.env`.

## Done when

- [ ] Sign up with email: the "verify" email arrives, from our sender name.
- [ ] "Continue with Google" works for a test user.
- [ ] "Forgot password" email arrives and its link opens.
- [ ] All keys are saved in the agreed place, and none is in a chat or on GitHub.

These checks need the real login from Duet. Before that, only create the accounts.

Menu names on these websites change sometimes. Can't find something? Look in the service's own help, then ask the PM.

**Not here:** Meta (WhatsApp, Instagram, Messenger) keys are milestone 2: [Meta setup](../integrations/meta/setup.md). AI provider keys are milestone 3.
