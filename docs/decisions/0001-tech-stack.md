---
title: "0001: Tech stack"
decision: mixed
updated: 2026-12-24
---

# 0001: Tech stack

> Up: [Decisions](README.md) · Related: [Architecture](../architecture/README.md), [0006 hosting](0006-hosting.md), [How we work](../process/how-we-work.md)

- `[CONFIRMED]` Backend: **Python, FastAPI**. Database: **Postgres** (hosted on Supabase for now, see [0008](0008-auth-and-database.md)).
- `[CONFIRMED]` (2026-12-24) Frontend: **Next.js** PWA, chosen over React + Vite.
- `[CONFIRMED]` **Frontend and backend stay fully separate** apps in this repo (`apps/api`, `apps/web`), and each is deployed on its own.
- `[CONFIRMED]` Each app runs both ways: in **Docker** and directly (`uvicorn` / `npm run dev`). Dockerfiles are written from the start, and how we deploy is decided at deployment time.
- `[CONFIRMED]` Job queue: **Postgres-based, the simplest option that works.** Job volume will be low, so no Redis or Celery.
- `[CONFIRMED]` Cost comes before scale at the start, but nothing we build may block scaling later.
- `[CONFIRMED]` **TDD, mainly while developing, on each developer's machine.** Write the failing test (red), make it pass (green), and run the whole suite so a new feature can't break another. The same tests are reused later in **GitHub Actions CI**.
- `[CONFIRMED]` Tooling: Python 3.13 + uv, SQLAlchemy + Alembic, **Procrastinate**, Tailwind + shadcn/ui, npm, pytest on real Postgres, Vitest + Playwright, API types generated from OpenAPI, ruff + ESLint/Prettier, CI on every pull request. Details: [setup-foundation design](../../openspec/changes/setup-foundation/design.md).
- `[CONFIRMED]` Fact: Meta's APIs are **not WebSocket**. We send messages with normal HTTP (REST) calls, and Meta delivers incoming messages to our server by **webhook** (an HTTP POST). We store them in the DB and show chat history from there ([research](../research/meta-platform.md)).
- `[CONFIRMED]` From our backend to the open browser: **SSE** (server-sent events). No WebSocket needed.
- `[CONFIRMED]` (2026-12-24) Website calls the REST API through **openapi-fetch** (typed from FastAPI's OpenAPI), so backend/website mismatches fail while coding.
- `[CONFIRMED]` (2026-12-24) **One backend server for now.** Live updates handled inside the backend (in memory → SSE); no LISTEN/NOTIFY. **Background jobs run inside the same backend**; no extra service. More servers can be added later.
- `[CONFIRMED]` (2026-12-24) Tests run on a separate local test database, never on real data.
- `[CONFIRMED]` (2026-12-25) Node 24 LTS, Postgres 17, latest stable Next.js, all pinned.
