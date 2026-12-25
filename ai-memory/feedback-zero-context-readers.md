---
name: feedback-zero-context-readers
description: Specs, plans and handovers must work for readers with no context (team or Duet); backend and screens share one contract from the start
metadata:
  type: feedback
---

Write every plan, spec and handover for someone who knows nothing about the project: what it is, who uses it, how it connects, then the task. Applies to the team and to Claude Duet.

- The team designs all UI ("a human touch"), inspired by the demos in `archive/demo/` (the PM likes their look); Duet does the backend, the APIs and the code connecting the web app to them.
- Backend and screens share one page from day one: what the screen expects, what the API gives (`docs/plan/screens-and-apis.md`).

**Why:** the PM (2026-12-25) said the people doing each feature have no context, and doesn't want the two halves joined and rebuilt at the end.
**How to apply:** new feature or milestone → add its row to `docs/product/explained.md` and its screens to the shared page before anyone builds. Terse specs stay terse ([[feedback-terse-specs]]); the explanation lives in the guide.
