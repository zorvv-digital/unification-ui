# Proposal: setup-foundation

> Docs: [0001 tech stack](../../../docs/decisions/0001-tech-stack.md) · [0006 hosting](../../../docs/decisions/0006-hosting.md) · [Ports](../../../docs/architecture/ports.md) · [System](../../../docs/architecture/system.md) · [How we work](../../../docs/process/how-we-work.md)

## Why

Every feature spec (2–13) builds on the same skeleton: two separate apps, a database, background jobs, live updates and a test setup. If the skeleton isn't agreed and built first, four developers will each invent their own, and features won't fit together. This change gives everyone the same base on day 1.

## What Changes

- **Backend app** `apps/api`: FastAPI project with module layout, settings, database connection, migrations, a health endpoint, and the ports/adapters folders.
- **Frontend app** `apps/web`: Next.js PWA with layout shell, design tokens, a typed API client generated from the backend's OpenAPI, and the test setup.
- **Database**: Postgres with migrations.
- **Background jobs** on Postgres (no Redis): run a job, retry on failure, run at a scheduled time.
- **Live updates**: our backend pushes events to open browsers over SSE, scoped to the business.
- **Run both ways**: each app runs in Docker and directly, with one Docker Compose file for the full stack.
- **Tests and CI**: backend and frontend test suites that run locally (TDD), and the same suites in GitHub Actions.

**In scope:** everything above, with no business features.
**Out of scope:** login, businesses and users (change 2, `identity-and-access`); Meta (change 3); deployment and hosting (decided at deployment time, [0006](../../../docs/decisions/0006-hosting.md)).

## Capabilities

### New Capabilities
- `platform/health`: the API reports whether it and its database are working.
- `platform/background-jobs`: run work in the background, with retries and scheduling, on Postgres.
- `platform/live-updates`: push events from the backend to connected browsers over SSE, only to users of the right business.

### Modified Capabilities
- None (first change).

## Impact

- New folders: `apps/api`, `apps/web`, `.github/workflows`, root `docker-compose.yml`.
- New dependencies (see design.md): uv, FastAPI, SQLAlchemy, Alembic, Procrastinate, pytest, ruff; Next.js, Tailwind, shadcn/ui, openapi-typescript, Vitest, Playwright.
- Every later change depends on this one.
