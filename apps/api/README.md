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

- **Files** are kept in `.data/files`.

## Test customers

Meta isn't connected yet, so these commands play the customer. Take the business id from the web address, after `/w/`. The API must be running: it receives the message, and open screens update by themselves.

**Quickest start:** `uv run python -m app.dev demo` makes a shop with a team, chats, contacts and products, and prints the links to open it as the admin or as a salesperson.

```bash
# 1. Once per business: a test WhatsApp, Instagram and Messenger
uv run python -m app.dev create-channels <business id>

# 2. As often as you like: a customer writes. The same name is the same customer
uv run python -m app.dev add-message <business id> whatsapp "Sara" --text "Is the blue one available?"
uv run python -m app.dev add-message <business id> instagram "Khalid" --image ~/blue.jpg
```

With Docker, put `docker compose exec api` in front and leave out `uv run`.

| To see | Add |
|---|---|
| WhatsApp after 24 hours (only a template) | `whatsapp … --days-ago 2` |
| Instagram, Messenger: only a person can reply | `instagram … --days-ago 2` |
| Instagram, Messenger: closed after 7 days | `instagram … --days-ago 8` |
| "Not sent" with Retry | reply with the text `fail` |

Your replies get a "sent" tick but go nowhere.

The real login and emails: set `AUTH_PROVIDER=supabase` and `EMAIL_SENDER=brevo` with their keys ([accounts and keys](../../docs/process/accounts-and-keys.md)).

## Connecting real channels

Set `CHANNEL_PROVIDER=meta` and the settings under it in `.env.example`; where each one comes from: [what to collect](../../docs/integrations/meta/collect-list.md). It refuses to start when one is missing. Meta must reach this API, so on your own computer it needs a tunnel, and `API_URL` is then the tunnel's address (Instagram comes back to it, and Instagram and Messenger load the files we send from it).

Every day it checks each connection, renews Instagram keys that end within 7 days, and deletes webhooks it has read after 30 days.

## The AI

`AI_RUNTIME=fake` (the default) is a pretend AI: no key, no internet. It looks for products and offers with the customer's words, so screens have something to show. The customer writes:

| Text | The pretend AI |
|---|---|
| `person` or `buy` | hands the chat over to the team |
| `fail` | can't answer, so the chat is marked |
| anything else | names the first product it finds, with its price and offer |

The pretend AI also adds tags, 20 seconds after the customer's last message: a customer who writes the name of a tag, for example `Electronics`, gets it.

The pretend builder (Report in the playground) reads the feedback the same way: `person` = it refuses, as for a locked rule; `fail` = "Couldn't update the AI"; anything else is added to the style.

Every business has an agent from the start, but the AI is off. Try it in the playground, or switch the AI on: `PATCH /api/v1/workspaces/<business id>/ai-controls` with `{"enabled": true}`, or the hook `useChangeAiControls`. It gives the team 60 seconds first; add `"human_first_s": 0, "delay_min_s": 0, "delay_max_s": 0` to see answers at once.

A real AI: set `AI_RUNTIME=agno` and `TOKEN_ENCRYPTION_KEY`, then choose the model. The command asks for the key and keeps it encrypted in the database:

```bash
uv run python -m app.cli set-ai-model openai gpt-6.1-terra --reasoning-effort low
```

Add `--workspace <business id>` for one business only. Providers: `openai`, `gemini`, `deepinfra`. The model must be able to use tools and strict JSON, and to read images.

**Trying the prompt.** The prompt is in `app/modules/ai/prompt_texts.py`, the builder's in `app/modules/playground/builder_prompt.py`. After a change, play the test chats (`tests/ai_chats/chats.py`) and the complaints (`complaints.py`) with a real AI; the prompt that adds tags is in `app/modules/tagging/classifier.py`, with its own chats (`tagging.py`); a second call judges each answer. It costs a little money, so it runs only when you give a key:

```bash
AI_LIVE_KEY=... uv run pytest tests/ai_chats/test_live.py -s
```

`AI_LIVE_PROVIDER` and `AI_LIVE_MODEL` choose another AI than the default.

## Webhooks from Meta

With `CHANNEL_PROVIDER=meta`, Meta delivers to `/webhooks/meta`. Every delivery is stored first (`webhook_events`), then a job reads it. One that failed 3 times stays there with its error. After the fix, read it again (the API must be running; a message is never saved twice):

```bash
uv run python -m app.adapters.meta.replay --failed      # or one: … replay <event id>
```

Sample deliveries for tests: `tests/fixtures/meta/`.

## Delete a customer's data

A customer asks by email. Check that it is really them (the same phone number or Instagram name), find the contact in the app, then:

```bash
uv run python -m app.tools.delete_customer --workspace <business id> --contact <contact id>
```

It shows what it will delete and asks. The contact, chats, messages, files and stored webhooks are then gone for good.

## Our admin panel

Give one of us access. The person must have logged in once; nobody can do this from the app.

```bash
uv run python -m app.cli make-platform-admin <email>
```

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
