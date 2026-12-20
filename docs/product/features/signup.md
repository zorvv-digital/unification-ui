---
title: Business signup
decision: confirmed
dev: not-started
updated: 2026-12-21
---

# Business signup

> Up: [Features](README.md) · Related: [Roles](../roles.md), [Platform admin](platform-admin.md), [0008 auth and database](../../decisions/0008-auth-and-database.md)

- `[CONFIRMED]` **Anyone can sign up** on the website and create their business. The person who signs up becomes its Owner/Admin.
- `[CONFIRMED]` Sign up with **Google** or **email + password**, via Supabase Auth. Same email = same account.

## Page `/signup`

- `[CONFIRMED]` "Continue with Google" button, then a form: full name, business name, email, password, Terms checkbox.
- `[CONFIRMED]` Password: at least 8 characters.

## Flow

- `[CONFIRMED]` The browser talks to **Supabase directly** for the login part, then calls our API to create the business.
- Email + password: form → Supabase signup → `POST /api/v1/workspaces {"name": "<business name>"}` → `/onboarding`.
- Google: Supabase Google login → new user goes to `/signup/business` ("What's your business name?") → `POST /api/v1/workspaces` → `/onboarding`. An existing user goes straight to their business.
- `[CONFIRMED]` Email verification **doesn't block**: the user can start using the app, and a reminder banner shows until they verify. A Google login counts as verified.
- Connecting WhatsApp / Instagram / Messenger is a **separate onboarding step**, not part of signup.
