---
title: Milestone 1 build plan
decision: mixed
dev: in-progress
updated: 2026-12-25
---

# Milestone 1: the app itself, built by Claude Duet

> Up: [Plan](README.md) · Related: [Roadmap](roadmap.md), [Spec plan](spec-plan.md), [Agent rules](../process/agent-rules.md)

- `[CONFIRMED]` (PM, 2026-12-25) Claude Duet builds as much of milestone 1 as possible, without the team. Target: 2 days. The team gets the parts that need a person.
- `[CONFIRMED]` (PM, 2026-12-25) Duet: backend, APIs, and the code that connects the web app to the APIs. **The team designs all screens.** Why: the PM wants a human touch in the design.
- `[CONFIRMED]` (PM, 2026-12-25) Both sides work from one shared page, [Screens and their APIs](screens-and-apis.md): what each screen expects, what the backend gives. Nothing is joined at the end.
- `[CONFIRMED]` (PM, 2026-12-25) Every reader starts without context. New here? Read [The product explained](../product/explained.md) first.
- `[CONFIRMED]` Real Meta connection is milestone 2. Milestone 1 uses test messages.
- `[PROPOSED]` Everything below, unless marked.

## In scope

| Spec | Tasks | Not now (why) |
|---|---|---|
| [setup-foundation](../../openspec/changes/setup-foundation/tasks.md) | all (6.3 is the team's) | |
| [identity-and-access](../../openspec/changes/identity-and-access/tasks.md) | 1.2–2.8 | 1.1 (person creates accounts) |
| [plans-and-usage](../../openspec/changes/plans-and-usage/tasks.md) | all | |
| [contacts](../../openspec/changes/contacts/tasks.md) | all | |
| [unified-inbox](../../openspec/changes/unified-inbox/tasks.md) | the rest | 3.4 and the template picker in 5.5 (campaigns); 5.7 (AI); 6.1 (Meta) |
| [agent-connectors](../../openspec/changes/agent-connectors/tasks.md) | 1.1–1.7, 2.1–2.6 | 1.8, 2.7 (AI) |
| [platform-admin](../../openspec/changes/platform-admin/tasks.md) | all | |
| [meta-channel-connection](../../openspec/changes/meta-channel-connection/tasks.md) | 2.1; from 9.1 only the port and the fake adapter | the rest (milestone 2). Why these two: the inbox needs the channel table and something to send through. |

## Screens: who does what

| Part | Who |
|---|---|
| Web project, typed API client, login session, live updates, one ready-to-use hook per API call (loading, error, data) with tests | Duet |
| Login, signup, invite, team, business settings, contacts, contact fields, products, files, instructions, offers, admin panel, limit messages (web tasks: identity 2.2–2.7, contacts 2.1–2.4, agent-connectors 2.1–2.6, platform-admin 2.1–2.2, plans 1.4) | Team |
| Inbox (unified-inbox 5.1–5.6, 5.8, 5.9). Look and feel: [the old demo](screens-and-apis.md#look-and-feel) | Team |
| Browser tests (identity 2.8, contacts 2.5, unified-inbox 5.10, platform-admin 2.3) | Duet, once the screens exist |

- Duet doesn't design team screens, not even a temporary version. It lists the ready hooks for each screen in `apps/web/README.md`, so the team only builds the look.
- "Web" in the order table below means Duet's part.

## Order

`[CONFIRMED]` (PM, 2026-12-25) Duet decides how many agents to use and how to split the work. Only what depends on what is fixed:

| Work | Needs first |
|---|---|
| setup-foundation | nothing |
| **API contract**: all milestone 1 endpoints with real shapes and example data, generated types, hooks ([why and how](screens-and-apis.md#how-both-sides-stay-together)) | setup-foundation |
| Team starts the screens | API contract |
| identity-and-access 1.2–1.6 | API contract |
| plans-and-usage 1.1–1.3 | identity 1.2 |
| identity 1.7–1.8 | plans 1.2 (member limit) |
| meta 2.1, channel port, fake adapter | identity 1.2 |
| identity web, agent-connectors | identity backend, plans 1.2 |
| contacts | identity backend, plans 1.2, meta 2.1 (contacts point to a channel) |
| platform-admin | plans-and-usage, meta 2.1 |
| unified-inbox | contacts 1.2, meta 2.1 + fake adapter, agent-connectors 1.2 (file storage, built once) |
| full test run, fixes, demo data, short report | everything above |

## Where features meet

One feature needs something a later one builds. Build the first with the simple version; the later one replaces it.

| Place | Until then | Completed by |
|---|---|---|
| Remove a member → their chats become unassigned | service returns 0 | unified-inbox 4.1 |
| Contact → Open chat; delete contact hides the chat | no button; hides only the contact | unified-inbox 1.2, 4.1 |
| After signup → `/onboarding` | opens the empty inbox | milestone 2 |
| New contact → "Send template" | button not shown | milestone 4 |
| Tags on contacts and chats; tag filter | not shown; the API filled `tags` in milestone 3 | milestone 3 |
| Inbox: AI switch, AI filter, handover, "Reply with AI" | not shown; the API filled `ai` in milestone 3 | milestone 3 |
| Menu: playground, campaigns, overview, channels | not shown | their milestone |

Never show a button that does nothing.

## Stand-ins (no real accounts needed)

Build the real adapter from the spec too (tested without the internet), except Meta. A setting chooses which one runs. Every stand-in refuses to start when the environment is production.

| Real | Stand-in |
|---|---|
| Supabase login | Local login, API and web: email + password accounts in the local database, a "Continue with Google" button that asks which test email to use, tokens signed with a local key. Same screens and rules as the real one. |
| Brevo and Supabase emails | Written to the log, with the link (invite, reset password, verify) |
| File storage | Local folder adapter |
| WhatsApp, Instagram, Messenger | Fake `Channel` adapter + two development commands: create test channels for a business; add a customer message (channel, customer, text or image, optional older date to test the 24-hour and 7-day rules). Both documented in `apps/api/README.md`. |

## Rules for every agent

**Which text wins** when two disagree: this page (for milestone 1) → the feature's spec in `openspec/changes/` → `docs/` → `ai-memory/`. Take the winner, note it in open questions, go on.

**Stay on the plan**
1. Read [AGENTS.md](../../AGENTS.md), [The product explained](../product/explained.md), this page, [Screens and their APIs](screens-and-apis.md), then the feature's `proposal.md`, `design.md`, `specs/`, `tasks.md` before coding. Background on the project and the PM: [ai-memory/](../../ai-memory/README.md).
2. Build only tasks in scope. No extra features, screens, settings or "nice to have" options. Simplest code that passes the scenarios.
3. Before an endpoint: find its screens in [Screens and their APIs](screens-and-apis.md) and return every field they show. Use the exact messages, paths, permission keys and limits from the specs.
4. Never change a `[CONFIRMED]` line, a file in `docs/decisions/` or a scenario to fit the code.
5. No new library or service that isn't named in a spec, except small test helpers; list those in the pull request.
6. `[PROPOSED]` values: build as written, keep them in one config place. Why: the PM may change them.
7. Something missing or unclear: pick the smallest safe option, add it to [open questions](../open-questions.md) as `[PROPOSED]`, go on. This replaces "stop and ask" in the other docs, for milestone 1 only.
8. Who does what: the table above and the "Owner" column in [tasks.xlsx](tasks.xlsx). `TBD` in `tasks.md` means nothing.

**Prove it**

9. Red, green: write the test first and show it fail (red), then write just enough code to make it pass (green). Test names = scenario names. Never delete, skip or weaken a test to get green.
10. After each feature: run the whole test suite, then compare the result with every scenario in its spec. Tick a task in `tasks.md` only when its scenarios pass.

**Git** `[CONFIRMED]` (PM, 2026-12-25)

11. Start every piece of work from the latest `main`.
12. Ignore the old branches on GitHub (`dev`, `feature/add-…`, `feature/product-interest-ui`, `fix/real-ai-provider`): an earlier version of the product. Don't build on them, copy from them or delete them.
13. One branch per piece of work, e.g. `feat/contacts-backend`. Never push to `main` directly.
14. Small commits: one thing each, tests pass, clear message, e.g. `feat(contacts): add search`.
15. A pull request for every branch (big features: backend and web apart). It says: task numbers, scenarios covered, anything done differently from the spec and why.
16. Merge your own pull request once all automatic checks (CI) pass; don't wait for the PM. Why: speed. A teammate reads the login, permission and business-separation code soon after.
17. The team works at the same time: Duet in `apps/api` and the web app's API code (`apps/web/src/lib`), the team in the screens. Never change the other side's branch.
18. Conflict: update from `main`, keep both sides' work, run all tests again, leave exactly one Alembic head. Never force-push.
19. No keys, `.env` files, customer data, phone numbers or installed packages (`node_modules`, `.venv`) in the repo. The main folder has no `.gitignore` yet: add it in the first commit.
20. `main` broken: undo with a new commit (`git revert`), then fix on a branch. Never erase history.

"Commit only when the PM asks" in [handoff](../process/handoff.md) and `ai-memory/` is for sessions with the PM, not for this build.

Setting names: use the ones in [Accounts and keys](../process/accounts-and-keys.md), and list them in `.env.example`.

**Tools**

21. Versions: Node 24, Postgres 17, Python 3.13. Cloud machines may come with others: install these.

**Stop and tell the PM** only for: an account, a key, a payment, something that can't be undone, or the same problem still failing after 3 different tries (go on with other work meanwhile).

## Done when

- All tasks in scope ticked, CI green on `main`.
- Every `#### Scenario` in the in-scope specs has a test with the same name, or is listed in the report with the reason (for example, it needs the AI). `tasks.md` names only some of them: `specs/` is the full list.
- An API test passes (as a browser test too, once the screens exist): sign up → create a business → invite a salesperson → a test customer message arrives → claim → reply.
- Every call in [Screens and their APIs](screens-and-apis.md) exists, and a test checks that its answer has the fields listed there.
- A test proves for every table that business A never sees business B's data.

## Needs a person

| What | Who |
|---|---|
| Connect Claude to the GitHub repo; protect `main` | PM |
| Supabase, Google login, Brevo and storage accounts (identity 1.1): [guide](../process/accounts-and-keys.md) | Ahmed |
| Shared style, inbox screens | Akshaj |
| Contacts, knowledge, admin screens | Libin |
| Signup, login, team, settings screens, limit messages | Ahmed |
| Try every screen on a computer and a phone with the [test checklist](milestone-1-test.md), report mistakes | team |
| Read the login, permission and business-separation code | team |
| Follow the setup guide on a clean computer | team |

## Start message for Duet

> Build milestone 1 of this repo. Read `AGENTS.md`, `docs/product/explained.md` (what the product is), `docs/plan/milestone-1.md` (your plan) and `docs/plan/screens-and-apis.md` (what each screen expects from the backend), and follow its scope, order and rules exactly. Read `ai-memory/` for background. Don't add anything that isn't in the specs, and don't design screens: our team does that, at the same time as you, using your API. So first deliver the API contract with example data, and tell me when it is merged. Work on the GitHub repo. Decide yourself how many agents to use and how to split the work. Work without waiting for me; write questions in `docs/open-questions.md`. Stop and tell me only if you need an account, a key, a payment, or something that can't be undone. Send me a short update after each feature: which scenarios pass, which don't, anything you did differently from the spec, what is next.
