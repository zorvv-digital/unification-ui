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
                                        │   (+ background jobs, live updates)
                                        ├──► Postgres (data + job queue)
                                        │
                         ports ──► Meta APIs · LLM providers · connectors
```

- `[CONFIRMED]` (2026-12-24) Two processes: `web` and `api`. One `api` server; background jobs and live updates run inside it.
- Postgres stores the data and the job queue, so we don't need Redis.
- Everything runs on one VPS with Docker Compose.
