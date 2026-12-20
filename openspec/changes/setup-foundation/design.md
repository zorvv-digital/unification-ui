# Design: setup-foundation

> Why: [proposal.md](proposal.md) · What: [specs/](specs/) · Docs: [0001 tech stack](../../../docs/decisions/0001-tech-stack.md), [Ports](../../../docs/architecture/ports.md)

## Context

The repo has no application code (the old demo is in `archive/`). Confirmed constraints: FastAPI + Postgres + Next.js PWA; **separate apps, deployed separately**; each runs **in Docker and directly**; a **Postgres-based job queue** (no Redis); **SSE** to the browser; ports and adapters; TDD locally, with the same tests in CI.

## Goals / Non-Goals

**Goals:** every developer can clone, run and test both apps on day 1, and every later spec has an agreed place to put its code.
**Non-Goals:** login and businesses (spec 2 provides the real logged-in user; here the stream uses a placeholder), deployment and hosting, PWA push (spec 13).

## Decisions

| # | Decision | Status | Alternatives considered |
|---|---|---|---|
| D1 | Python **3.13**, managed with **uv** | `[CONFIRMED]` | pip, poetry |
| D2 | **SQLAlchemy 2 (async) + Alembic** migrations | `[CONFIRMED]` | SQLModel, raw SQL |
| D3 | **Procrastinate** job queue on Postgres | `[CONFIRMED]` | Our own table + worker |
| D4 | **Tailwind + shadcn/ui**, installed with **npm** | `[CONFIRMED]` | MUI, Mantine; pnpm |
| D5 | **pytest against a real Postgres** (separate test database) | `[CONFIRMED]` | SQLite |
| D6 | **Vitest + Testing Library**, plus **Playwright** for key end-to-end flows | `[CONFIRMED]` | Vitest only |
| D7 | Frontend API types **generated from FastAPI's OpenAPI** | `[CONFIRMED]` | Hand-written types |
| D8 | **ruff** (Python), **ESLint + Prettier** (TypeScript) | `[CONFIRMED]` | — |
| D9 | **CI on every pull request**: lint, tests, build | `[CONFIRMED]` | — |
| D10 | **Node 22 LTS**, **Postgres 17**, Next.js latest stable at setup (App Router, TypeScript strict), all versions pinned | `[PROPOSED]` | — |
| D11 | Generated types used through **openapi-fetch**, a small typed fetch wrapper | `[PROPOSED]` | Hand-written fetch |
| D12 | Live updates: Postgres **LISTEN/NOTIFY** on one channel. Each event is small (business ID, type, IDs), and the browser re-fetches the details. NOTIFY payloads are limited to about 8 KB. | `[PROPOSED]` | Polling |
| D13 | The API process holds one listening database connection and fans events out to open SSE streams for the matching business | `[PROPOSED]` | One DB connection per browser |
| D14 | Test database: same Postgres container, separate `unified_test` database. CI uses a Postgres service container. | `[PROPOSED]` | testcontainers |

## Folder layout `[PROPOSED]`

```
apps/api/
  pyproject.toml  uv.lock  Dockerfile  .env.example  alembic.ini
  migrations/                     Alembic versions
  app/
    main.py                       creates the FastAPI app, includes routers
    core/                         config.py (env settings), db.py (engine/session), logging.py
    ports/                        interfaces: llm.py, agent_runtime.py, channel.py, queue.py, realtime.py, storage.py
    adapters/                     vendor code, one folder per vendor (filled by later specs)
    jobs/                         Procrastinate app + job registry
    realtime/                     publish() + SSE endpoint
    modules/<feature>/            router.py, service.py, models.py, schemas.py (one folder per feature spec)
  tests/                          conftest.py (test DB, client), mirrors app/
apps/web/
  package.json  Dockerfile  .env.example
  src/app/                        Next.js routes (App Router)
  src/components/ui/              shadcn components
  src/lib/api/                    schema.d.ts (generated) + client.ts
  src/lib/realtime/               EventSource wrapper with auto-reconnect + refetch
  public/manifest.webmanifest     PWA manifest + icons
  tests/ (Vitest)  e2e/ (Playwright)
docker-compose.yml                postgres, api, worker, web
.github/workflows/ci.yml
```

Rule: a feature only touches `modules/<its feature>/`, its migrations and its own UI routes. Cross-feature calls go through the other feature's `service.py`, never its tables.

## Data model

- Procrastinate's own tables (created by its migration, run through Alembic).
- No business tables yet. Spec 2 adds `users` and `workspaces`.

## API endpoints

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | none | API + DB status ([spec](specs/platform/health/spec.md)) |
| GET | `/events` | logged in | SSE stream for the user's current business ([spec](specs/platform/live-updates/spec.md)) |
| GET | `/openapi.json` | none (dev) | Source for the generated frontend types |

## Screens and states

- An app shell only: sidebar and header placeholders, and an empty home page that shows API health (ok or degraded). It proves the frontend, API and types work end to end.
- A connection badge: "Live" while the SSE stream is open, "Reconnecting…" while it is down.

## Background jobs

- `example.echo`: a test-only job to prove enqueue, retry and schedule. Not registered in production.
- Worker command: `procrastinate --app=app.jobs.app worker`. It runs as a separate process and container.

## Errors and edge cases

- DB down at startup: the API still starts, and `/health` reports `degraded`.
- SSE: a heartbeat comment every 15 s keeps proxies from closing the stream. On reconnect, the client re-fetches visible data.
- NOTIFY payload too big: `publish()` rejects payloads over 7 KB with a clear error during development.

## Security

- `/events` filters strictly by the logged-in user's current business. A test proves business B never receives business A's events.
- Until spec 2 exists, login is a replaceable dependency (`get_current_user`). Tests override it, and with no override it returns 401.
- Secrets only come from environment variables (`.env`, which is never committed). `.env.example` lists the names only.
- CORS allows only the configured web origin.

## Manual steps (done by a person)

1. Install Docker Desktop, uv, Node 22 and Git.
2. Copy `apps/api/.env.example` → `.env` and `apps/web/.env.example` → `.env.local`.
3. On GitHub, protect `main` so it requires the CI check to pass before merging.
4. Confirm both ways of running work, and record the commands in `apps/*/README.md`:
   - Docker: `docker compose up`
   - Direct: `uv run fastapi dev` (api), `uv run procrastinate ... worker` (worker), `npm run dev` (web)

## AI-assistant steps

- Start each task with: *"Implement task X.Y of openspec change setup-foundation. Read AGENTS.md first. Use the ponytail and karpathy-guidelines skills. Write the test first, show it failing, then make it pass."*
- After each group, ask the assistant to run the full test suite and lint.
- Never let the assistant add a dependency that isn't listed in this design without asking the PM.

## Values to confirm `[PROPOSED]`

| Value | Where | Proposed |
|---|---|---|
| Job retry attempts | background-jobs spec | 3, with increasing delay |
| Scheduled-job tolerance | background-jobs spec | runs within 1 minute of its time |
| Live update delay | live-updates spec | delivered within 2 seconds |
| SSE heartbeat | design | every 15 s |

## Risks / Trade-offs

- [Web and API on different domains complicate login cookies] → Spec 2 must decide the cookie/token approach with this in mind.
- [LISTEN/NOTIFY uses one long-lived DB connection per API process] → Fine for our scale. The Realtime port allows switching to Redis later.
- [Procrastinate is less known than Celery] → Small API surface, and it sits behind the Queue port.
