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
| D10 | **Node 24 LTS**, **Postgres 17**, Next.js latest stable at setup (App Router, TypeScript strict), all versions pinned | `[CONFIRMED]` | — |
| D11 | Generated types used through **openapi-fetch**, a small typed fetch wrapper | `[CONFIRMED]` | Hand-written fetch |
| D12 | **One backend server, one process.** Live updates in memory: `publish()` → open SSE streams of the matching business. Event = business ID, type, IDs; browser re-fetches details. Why: only one server now; behind the Realtime port, so a shared channel can be added with a second server. | `[CONFIRMED]` | Postgres LISTEN/NOTIFY, Redis |
| D13 | Background jobs (Procrastinate worker) run **inside the backend process**. Why: AI replies are created in jobs; from a separate process, in-memory live updates (D12) would not reach the browser. | `[CONFIRMED]` | Separate worker process that calls the backend over HTTP |
| D14 | Test database: same Postgres container, separate `unified_test` database. CI uses a Postgres service container. | `[CONFIRMED]` | testcontainers |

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
  src/components/<feature>/       the team's screens, one folder per feature
  src/lib/api/                    schema.d.ts (generated) + client.ts + <feature>.ts (its hooks)
  src/lib/realtime/               SSE client over `fetch` (Bearer header) with auto-reconnect + refetch
  public/manifest.webmanifest     PWA manifest + icons
  tests/ (Vitest)  e2e/ (Playwright)
docker-compose.yml                postgres, api, web
.github/workflows/ci.yml
```

Rule: a feature only touches `modules/<its feature>/`, its migrations and its own UI routes. Cross-feature calls go through the other feature's `service.py`, never its tables.

## Data model

- Procrastinate's own tables (created by its migration, run through Alembic).
- `job_errors` (`job_id`, `error`, `created_at`) `[PROPOSED]`. Why: Procrastinate keeps only the status of a failed job, not its error.
- No business tables yet. Spec 2 adds `users` and `workspaces`.

## API endpoints

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | none | API + DB status ([spec](specs/platform/health/spec.md)) |
| GET | `/api/v1/workspaces/{wid}/events` | member | SSE stream for this business, Bearer token like every other call. Why not `EventSource`: it can't send the login header, and a token in the address ends up in logs ([spec](specs/platform/live-updates/spec.md)) |
| GET | `/openapi.json` | none (dev) | Source for the generated frontend types |

## Screens and states

- An app shell only: sidebar and header placeholders, and an empty home page that shows API health (ok or degraded). It proves the frontend, API and types work end to end.
- A connection badge: "Live" while the SSE stream is open, "Reconnecting…" while it is down.

## Background jobs

- `example.echo`: a test-only job to prove enqueue, retry and schedule. Not registered in production.
- The Procrastinate worker starts and stops with the FastAPI app (lifespan). No separate process or container. Blocking or CPU-heavy job code runs in a thread, so it does not hold up web requests.
- Timers are due times stored in Postgres, not countdowns. Overdue at startup → runs at once, after the feature's own re-checks.
- Queue rules `[CONFIRMED]` (2026-12-24; checked in Procrastinate 3.12.0 source):
  - Q1 Two workers in the same process: `fast` (incoming messages, sending, AI replies, alerts) and `slow` (campaigns, birthday, imports, tagging, cleanup). Several jobs at once in each; numbers set by a load test. Why: the default is one job at a time, so a campaign would hold up AI replies.
  - Q2 Shutdown: set `shutdown_graceful_timeout` (default waits forever). Regular check with `get_stalled_jobs()` → re-queue. Why: a job cut off by a crash stays `doing`; nothing restarts it by itself.
  - Q3 Raise periodic `max_delay` to 24 h. Why: the default skips a daily job if the backend was down more than 10 min after its time.
  - Q4 A send cut off midway is not repeated automatically; marked failed, a person can retry. Why: Meta may already have accepted it → the customer would get it twice.

## Errors and edge cases

- DB down at startup: the API still starts, and `/health` reports `degraded`.
- SSE: a heartbeat comment every 15 s keeps proxies from closing the stream. On reconnect, the client re-fetches visible data.

## Security

- The stream sends only events of `{wid}`, after the membership check; it closes when the person is removed or the business is blocked. A test proves business B never receives business A's events.
- Until spec 2 exists, login is a replaceable dependency (`get_current_user`). Tests override it, and with no override it returns 401.
- Secrets only come from environment variables (`.env`, which is never committed). `.env.example` lists the names only.
- CORS allows only the configured web origin.

## Manual steps (done by a person)

1. Install Docker Desktop, uv, Node 24 and Git.
2. Copy `apps/api/.env.example` → `.env` and `apps/web/.env.example` → `.env.local`.
3. On GitHub, protect `main` so it requires the CI check to pass before merging.
4. Confirm both ways of running work, and record the commands in `apps/*/README.md`:
   - Docker: `docker compose up`
   - Direct: `uv run fastapi dev` (api + jobs), `npm run dev` (web)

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
- [In-memory live updates work with one backend process only] → Run exactly one. Before adding a second server or process, add a shared channel behind the Realtime port.
- [Procrastinate is less known than Celery] → Small API surface, and it sits behind the Queue port.
