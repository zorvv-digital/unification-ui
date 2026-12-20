# Tasks: multi-business-overview

Owner **TBD** (assigned later). Format: `owner · hours · depends · tests first`.

## 1. Backend

- [ ] 1.1 `modules/insights`: service computing business-tz day/range → UTC; overview + report functions over other services (faked in tests). — TBD · 3h · identity-and-access, unified-inbox, contacts, ai-agent-runtime count functions · tests: Counts correct, Today uses business timezone, Per channel
- [ ] 1.2 `GET /api/v1/overview` router + schemas; partial-failure card. — TBD · 2h · 1.1 · tests: Two businesses, No login, Not a member
- [ ] 1.3 `GET /api/v1/workspaces/{id}/reports` router; validation; 403/404. — TBD · 2h · 1.1 · tests: Counts, Bad range, Default range, Salesperson, Other business
- [ ] 1.4 Integration test on real Postgres with seeded inbox/contacts/handover rows (once those modules exist). — TBD · 2h · 1.2, 1.3 · this test

## 2. Web

- [ ] 2.1 `gen:api`; `/overview` grid, card states, nav visibility rule (V2). — TBD · 3h · 1.2 · tests: render loading/empty/error/counts
- [ ] 2.2 Card click → switch business → `/inbox` (+ filters from count links). — TBD · 2h · 2.1, identity-and-access switcher · tests: Card click
- [ ] 2.3 `/reports` page: range picker, tiles, per-channel table, hidden for sales. — TBD · 3h · 1.3 · tests: render states, range → query params

## 3. Docs

- [ ] 3.1 Update multi-business.md + reports.md dev status; docs link check. — TBD · 0.5h · all · none
