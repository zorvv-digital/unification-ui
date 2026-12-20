---
title: Multi-business view
decision: confirmed
dev: not-started
updated: 2026-12-17
---

# Multi-business view

> Up: [Features](README.md) · Related: [Roles](../roles.md), [Data model](../../architecture/data-model.md)

- `[CONFIRMED]` A user can see all the businesses under them. It must not ship half-working, so it gets a properly planned spec.
- `[CONFIRMED]` The owner delegated the build decision on complexity to the architect. Decision: **build it, in two steps**:
  1. **Business switcher**, built with login. Low complexity: a user already belongs to several businesses through memberships, so switching only changes which business ID the app uses.
  2. **Overview page** with one card per business (unread chats, chats waiting after a handover, today's new leads). Built **after** the inbox and handover exist, because it only counts their data. It is read-only, so it carries little risk.
