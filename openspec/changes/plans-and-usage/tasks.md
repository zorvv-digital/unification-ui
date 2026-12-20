# Tasks: plans-and-usage

Owner **TBD**. Format: `owner · hours · depends · tests first`.

## 1. Data

- [ ] 1.1 Migration: `plans`, `plan_entitlements`, `subscriptions`, `usage_events` + seed trial/standard (values from PM). Verify up/down. — TBD · 2h · identity-and-access 2.1 · migration + seed test

## 2. Service

- [ ] 2.1 `get_subscription`, `check`, `require`, counters registry. Scenarios: New plan without code, Flag off, Limit reached, Under limit, Unlimited. — TBD · 3h · 1.1 · 5 tests
- [ ] 2.2 `record_usage` idempotent + monthly SUM (Asia/Dubai). Scenarios: AI reply recorded, Retry duplicate, Month rollover. — TBD · 3h · 1.1 · 3 tests
- [ ] 2.3 Expiry rules (`EXPIRY_BLOCKED`, humans never blocked). Scenarios: Expired, Renewed, AI cap reached. — TBD · 2h · 2.1 · 3 tests
- [ ] 2.4 Isolation. Scenario: Other business usage. — TBD · 1h · 2.2 · 1 test

## 3. Integrations

- [ ] 3.1 Signup creates default subscription. Scenario: Signup. — TBD · 1h · 2.1, identity-and-access 4.1 · 1 test
- [ ] 3.2 Seats counter + invite `require`. — TBD · 1h · 2.1, identity-and-access 7.1 · 1 test
- [ ] 3.3 `/me` adds `plan {key, expired}`. — TBD · 1h · 2.1, identity-and-access 5.1 · 1 test

## 4. API

- [ ] 4.1 `GET /workspaces/{id}/plan` + error mapping (`plan_limit`, `plan_expired`). Scenarios: Owner views, Sales views, Other business. — TBD · 2h · 2.3 · 3 tests

## 5. Web

- [ ] 5.1 `/w/{id}/settings/plan` page. — TBD · 3h · 4.1 · 3 Vitest (ok, expired, loading)
- [ ] 5.2 Shell banners (ending soon, expired, AI cap) + `plan_limit` toast in API client. — TBD · 2h · 3.3 · 3 Vitest

## 6. Docs

- [ ] 6.1 Update `data-model.md`, 0004 links; module README listing keys for other changes. Link check. — TBD · 1h · all · none
