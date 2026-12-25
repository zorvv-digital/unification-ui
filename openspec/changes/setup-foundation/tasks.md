# Tasks: setup-foundation

Owner: **Duet**, except 6.3. Format: `owner · estimate · depends on · tests first`.

## 1. Backend skeleton

- [x] 1.1 Create `apps/api` with uv (Python 3.13), FastAPI, the folder layout from design.md, settings from env, and ruff. Verify `uv run fastapi dev` starts and `uv run ruff check` passes. — Duet · 2h · none · tests: none (scaffold)
- [x] 1.2 Add the port interfaces (`app/ports/*.py`) as empty abstract classes with docstrings. Verify they import cleanly. — Duet · 1h · 1.1 · tests: an import test

## 2. Database

- [x] 2.1 Add SQLAlchemy async engine/session, Alembic and the `unified_test` test database setup in `tests/conftest.py`. Verify `alembic upgrade head` runs on an empty DB. — Duet · 3h · 1.1 · tests: a fixture test that opens a session and runs `SELECT 1`

## 3. Health check

- [x] 3.1 Implement `GET /health`. Verify the scenarios in `specs/platform/health/spec.md` pass (ok, DB down, no secrets in the error). — Duet · 2h · 2.1 · tests first: 3 scenario tests

## 4. Background jobs

- [x] 4.1 Add Procrastinate with its schema in Alembic, two workers (`fast`, `slow`) started from the FastAPI lifespan, and a test-only `example.echo` job. Verify the "enqueued and run", "survive restarts" and "slow work doesn't hold up fast work" scenarios. — Duet · 4h · 2.1 · tests first: 3 scenario tests
- [x] 4.2 Add retry (3 attempts, increasing delay) and scheduling. Verify the retry, permanent failure, scheduled and recurring scenarios. — Duet · 3h · 4.1 · tests first: 4 scenario tests
- [x] 4.3 Restart rules Q2–Q4: shutdown timeout, re-queue stalled jobs, missed daily jobs up to 24 h, a cut-off send isn't repeated. — Duet · 3h · 4.2 · tests first: 3 scenario tests

## 5. Live updates

- [x] 5.1 Implement `publish(workspace_id, type, data)` in memory, behind the Realtime port. Verify publishing from the API and from a background job both reach a listener. — Duet · 3h · 4.1 · tests first: publish-from-API and publish-from-job tests
- [x] 5.2 Implement `GET /api/v1/workspaces/{wid}/events` (SSE), filtered by business, with a 15 s heartbeat and a replaceable `get_current_user`. Verify the delivery, no-cross-business and 401 scenarios. — Duet · 3h · 5.1 · tests first: 3 scenario tests

## 6. Frontend skeleton

- [x] 6.1 Create `apps/web` (Next.js, TypeScript strict, npm), Tailwind + shadcn/ui, ESLint + Prettier, Vitest + Testing Library, and the PWA manifest. Verify `npm run dev`, `npm run lint` and `npm test` work. — Duet · 3h · none · tests: one sample component test
- [x] 6.2 Add the app shell (sidebar, header) and a home page showing API health. Verify a Vitest test renders "ok" and "degraded" from mocked responses. — Duet · 2h · 6.1, 7.1 · tests first: 2 render tests
- [ ] 6.3 Shared style from the old demo: colours, text sizes, buttons, form fields, menu, table, pop-up, loading/empty/error looks, computer and phone. — Akshaj · 4h · 6.2 · tests: one render test per shared piece

## 7. API types

- [x] 7.1 Add `npm run gen:api` (openapi-typescript from `/openapi.json`) and `src/lib/api/client.ts` (openapi-fetch). Verify that calling `/health` type-checks and works. — Duet · 2h · 3.1, 6.1 · tests: a client test against a mocked fetch

## 8. Live updates in the browser

- [x] 8.1 Add the SSE client over `fetch` with the Bearer header, auto-reconnect and refetch, and the "Live / Reconnecting…" badge. Verify the reconnect scenario. — Duet · 3h · 5.2, 6.2 · tests first: a reconnect test (Vitest with a fake EventSource)

## 9. Docker and running both ways

- [x] 9.1 Add Dockerfiles for api and web, and a root `docker-compose.yml` (postgres, api, web). Verify `docker compose up` gives a working home page showing health "ok". — Duet · 3h · 6.2 · tests: manual check, recorded in the README
- [x] 9.2 Write `apps/api/README.md` and `apps/web/README.md` with both ways to run (Docker and direct) and how to run the tests. Verify a teammate can follow them on a clean machine. — Duet · 1h · 9.1 · tests: none

## 10. CI

- [x] 10.1 Add `.github/workflows/ci.yml`: the api job (ruff, pytest against a Postgres service) and the web job (lint, type-check, Vitest, build). Verify a pull request shows both jobs green. — Duet · 2h · 3.1, 6.1 · tests: the existing suites
- [x] 10.2 Add one Playwright end-to-end test (home page shows health "ok" with the full stack running) and run it in CI. Verify it passes in CI. — Duet · 2h · 9.1, 10.1 · tests: this e2e test

## 11. Docs and wrap-up

- [x] 11.1 Update `docs/architecture/system.md` and `ports.md` dev status to `done`, and check that the folder layout in the docs matches the code. Verify the docs link check passes. — Duet · 1h · all · tests: none
