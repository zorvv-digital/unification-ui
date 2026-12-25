# Backend (`apps/api`)

FastAPI + Postgres. Background jobs and live updates run inside the same process, so run **exactly one**.

## Run it

You need [Docker](https://docs.docker.com/desktop/). For the direct way also [uv](https://docs.astral.sh/uv/getting-started/installation/); it installs Python 3.13 by itself.

**Everything in Docker** (from the main folder): `docker compose up --build`

| What | Address |
|---|---|
| Web app | http://localhost:3000 |
| API, with a page to try every call | http://localhost:8000/docs |

**Directly**, when you work on the backend:

```bash
docker compose up -d postgres      # from the main folder
cd apps/api
cp .env.example .env               # first time only
uv sync
uv run alembic upgrade head        # after every pull: brings the database up to date
uv run fastapi dev                 # http://localhost:8000
```

## Test it

```bash
uv run pytest                      # needs the Postgres from above
uv run ruff check && uv run ruff format --check
```

Tests use their own database, `unified_test`. It is emptied on every run; your own data is never touched. Another Postgres: set `TEST_DATABASE_URL` (the name must start with `unified_test`).

## Test login and test emails

No account or key is needed: the settings in `.env.example` use stand-ins, which refuse to start in production.

- **Login:** accounts live in your own database. "Continue with Google" asks which test email to be.
- **Skip the login screen:** open http://localhost:8000/api/v1/local-login/as?email=omar@example.com. It makes the account if needed and opens the web app as that person.
- **Emails** (invite, reset password, verify) are written to the log of the API, with their link.

The real login and emails: set `AUTH_PROVIDER=supabase` and `EMAIL_SENDER=brevo` with their keys ([accounts and keys](../../docs/process/accounts-and-keys.md)).

## Where things go

| Folder | What |
|---|---|
| `app/core/` | settings, database, errors, login check |
| `app/ports/` | our own interfaces to outside services |
| `app/adapters/` | the code for one outside service each |
| `app/jobs/` | background jobs: `@job(...)` registers one, `enqueue(...)` adds work |
| `app/realtime/` | live updates: `publish(...)` after the commit |
| `app/modules/<feature>/` | one feature: router, service, models, schemas |
| `migrations/` | database changes: `uv run alembic revision --autogenerate -m "add contacts"` |

A feature touches only its own folder and its own migrations. It calls another feature through that feature's `service.py`, never through its tables.
