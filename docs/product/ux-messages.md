---
title: User messages (UX rule)
decision: confirmed
updated: 2026-12-23
---

# User messages (UX rule)

> Up: [Product](README.md) · Related: [Features](features/README.md)

- `[CONFIRMED]` Every action shows a **clear, specific message** in both success and error cases (toast, inline text or dialog). Never a generic "Something went wrong" when the cause is known.
- `[CONFIRMED]` Explain consequences **before** destructive actions (e.g. "Ahmed's 12 chats will become unassigned").
- `[CONFIRMED]` Goal: the user always understands what happened and what to do next. No confusion.
- Examples: invite opened with a different Google account → "You're signing in as a@x.com, but this invite is for b@y.com. Sign in with b@y.com."
