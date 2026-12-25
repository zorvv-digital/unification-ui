# Web app (`apps/web`)

Next.js. It shows what the backend (`apps/api`) sends and decides nothing important by itself.

## Run it

**Everything in Docker** (from the main folder): `docker compose up --build`, then open http://localhost:3000.

**Directly**, when you work on screens. You need Node 24, and the backend running ([how](../api/README.md)):

```bash
cd apps/web
cp .env.example .env.local         # first time only
npm install
npm run dev                        # http://localhost:3000
```

## Test it

```bash
npm test                           # component tests
npm run lint
npm run typecheck
npx playwright install chromium    # first time only
npm run e2e                        # in a real browser; needs the whole app running
```

## Where things go

| Folder | What | Who |
|---|---|---|
| `src/app/` | pages | team |
| `src/components/` | pieces of screens; `ui/` holds the shadcn/ui ones (`npx shadcn add button`) | team |
| `src/lib/api/` | typed calls to the backend, one hook per call | Duet |
| `src/lib/realtime/` | live updates | Duet |

## Types from the backend

`src/lib/api/schema.d.ts` is generated, never edited. After a change in the backend, with the backend running: `npm run gen:api`. CI fails when it doesn't match.
