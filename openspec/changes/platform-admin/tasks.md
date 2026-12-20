# Tasks: platform-admin

Owner **TBD**. Format: `owner · hours · depends · tests first`.

## 1. Data + access

- [ ] 1.1 Migration: `users.is_platform_admin`; `workspaces.status`, `blocked_*`. CLI `make-platform-admin`. — TBD · 2h · identity-and-access 2.1 · migration + CLI test
- [ ] 1.2 `require_platform_admin` dep (404). Scenarios: Normal user, Platform admin. — TBD · 1h · 1.1 · 2 tests

## 2. API

- [ ] 2.1 `GET /admin/workspaces` (search, filters, paging). Scenarios: Search, Filter. — TBD · 3h · 1.2, plans-and-usage 2.1 · 2 tests
- [ ] 2.2 `GET /admin/workspaces/{id}` + `GET /plans`. — TBD · 2h · 2.1 · 1 test
- [ ] 2.3 `PUT …/subscription`. Scenarios: Renew, Past date. — TBD · 2h · 2.2 · 2 tests
- [ ] 2.4 Block/unblock + check in `get_membership` + `/me` fields. Scenarios: Block, Unblock, Shared member. — TBD · 3h · 1.1 · 3 tests
- [ ] 2.5 Audit calls (stub until change 13). — TBD · 1h · 2.3, 2.4 · 1 test

## 3. Web

- [ ] 3.1 `/admin` list page. — TBD · 3h · 2.1 · 3 Vitest
- [ ] 3.2 `/admin/w/{id}` detail, change-plan dialog, block/unblock dialogs. — TBD · 4h · 2.2–2.4 · 4 Vitest
- [ ] 3.3 Suspended screen in `/w/{id}` layout. Scenario: Member sees suspended. — TBD · 1h · 2.4 · 1 Vitest

## 4. E2E + docs

- [ ] 4.1 Playwright: admin blocks business → member sees suspended → unblock. — TBD · 2h · 3.2, 3.3 · e2e
- [ ] 4.2 Update `platform-admin.md`, `data-model.md`. Link check. — TBD · 1h · all · none
