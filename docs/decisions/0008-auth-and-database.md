---
title: "0008: Auth and database (Supabase)"
decision: confirmed
updated: 2026-12-21
---

# 0008: Auth and database (Supabase)

> Up: [Decisions](README.md) · Related: [0001 tech stack](0001-tech-stack.md), [0006 hosting](0006-hosting.md), [Signup](../product/features/signup.md)

- `[CONFIRMED]` Login methods: **Google** and **email + password**. No Facebook login, no phone login in v1.
- `[CONFIRMED]` Login is handled by **Supabase Auth** (passwords, Google, sessions, email verification, password reset).
- `[CONFIRMED]` **Same email = same account**, whichever method is used.
- `[CONFIRMED]` The database is **Supabase Postgres for now**. It may change later.
- `[CONFIRMED]` **Supabase cloud** (not self-hosted).
- `[CONFIRMED]` Guard rails so we can move off Supabase later:
  - Supabase is used as a **plain Postgres database**: only SQLAlchemy + Alembic. No row-level security, no Supabase auto-APIs, no browser-to-database calls.
  - The backend checks login tokens through an **`AuthProvider` port**, so Supabase Auth can be swapped without touching feature code.
