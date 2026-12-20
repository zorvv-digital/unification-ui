---
title: "0009: Login and local development"
decision: confirmed
updated: 2026-12-21
---

# 0009: Login and local development

> Up: [Decisions](README.md) · Related: [0008 auth and database](0008-auth-and-database.md), [Login](../product/features/login.md)

- `[CONFIRMED]` After login, open the user's last-used business; provide a business switcher in the top bar.
- `[CONFIRMED]` Password reset uses Supabase's reset email and returns to `/reset-password`.
- `[CONFIRMED]` Keep the user logged in until logout.
- `[CONFIRMED]` Decide salesperson login on the Team page.
- `[CONFIRMED]` Developers share one cloud Supabase dev project; they do not each run Supabase CLI locally.
- `[CONFIRMED]` Login calls `GET /api/v1/me` and receives `{ "user": ..., "workspaces": [...] }`.
- `[CONFIRMED]` Store `memberships.last_used_at` for last-used business selection.
- `[CONFIRMED]` Automated tests run on a **local Postgres in Docker**, with the `AuthProvider` faked. Not on the shared Supabase project.
