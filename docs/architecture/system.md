---
title: System shape
decision: proposed
dev: not-started
updated: 2026-12-17
---

# System shape

> Up: [Architecture](README.md) · Related: [0001 tech stack](../decisions/0001-tech-stack.md), [0006 hosting](../decisions/0006-hosting.md), [Ports](ports.md)

`[PROPOSED]`

```
Browser (PWA) ──► Caddy (HTTPS) ──► web: Next.js
                                └─► api: FastAPI ◄── Meta webhooks
                                        │
                     worker (jobs) ◄──► Postgres (data + queue + notifications)
                                        │
                         ports ──► Meta APIs · LLM providers · connectors
```

- Three processes: `web`, `api` and `worker`.
- Postgres stores the data, the job queue and live-update notifications, so we don't need Redis.
- Everything runs on one VPS with Docker Compose.
