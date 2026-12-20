---
title: "0006: Hosting"
decision: confirmed
updated: 2026-12-21
---

# 0006: Hosting

> Up: [Decisions](README.md) · Related: [0001 tech stack](0001-tech-stack.md), [0008 auth and database](0008-auth-and-database.md)

- `[CONFIRMED]` The API and web apps will be hosted on **Render or AWS**. The final choice is made at deployment time. It doesn't affect development.
- `[CONFIRMED]` The database and login run on **Supabase cloud**, separate from the app host ([0008](0008-auth-and-database.md)).
- `[CONFIRMED]` The apps must run both in Docker and directly, so either host works ([0001](0001-tech-stack.md)).
