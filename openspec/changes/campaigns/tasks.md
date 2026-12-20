# Tasks: campaigns

Owner **TBD** (assigned later). Format: `owner · hours · depends · tests first`.

## 1. Database

- [ ] 1.1 Migration: `templates`, `campaigns`, `campaign_recipients` + uniques (birthday yearly dedupe). — TBD · 2h · unified-inbox 1.1, contacts (contacts) · migration test

## 2. Templates

- [ ] 2.1 Template validator + renderer (pure; vars, examples, en/ar). Scenario: Invalid body. — TBD · 2h · none · unit tests
- [ ] 2.2 `POST/GET/DELETE /templates`, duplicate, R6. Scenarios: Submitted, Name taken, R6 off, Other business. — TBD · 3h · 1.1, 2.1 · 4 tests (fake Meta API)
- [ ] 2.3 `submit_template` job + Graph client call. — TBD · 2h · 2.2, meta-channel-connection (Graph client) · job test
- [ ] 2.4 Template status webhook handler + `/templates/sync`. Scenarios: Approved, Rejected. — TBD · 2h · 2.3 · 2 fixture tests

## 3. Campaigns

- [ ] 3.1 Audience resolver (filters, opt-in, phone, dedupe). Scenarios: Excluded, Other business contacts. — TBD · 3h · 1.1, contacts, tagging · 2 tests
- [ ] 3.2 Campaign CRUD + `audience-preview`. Scenarios: Draft, Template not approved. — TBD · 3h · 3.1, 2.2 · 2 tests
- [ ] 3.3 Test send. Scenario: Test. — TBD · 2h · 3.2, unified-inbox 4.2 · test with fake sender
- [ ] 3.4 Send now / schedule / cancel / resume. Scenarios: Scheduled, Cancel, Past time, R6 off. — TBD · 3h · 3.2 · 4 tests
- [ ] 3.5 `run_campaign` + `send_campaign_batch` (throttle, idempotent, SKIP LOCKED). Scenario: Opted out. — TBD · 4h · 3.4 · restart-idempotency + skip tests
- [ ] 3.6 Limits + auto-pause. Scenarios: Over limit, Template paused. — TBD · 3h · 3.5, meta-channel-connection (tier lookup) · 2 tests
- [ ] 3.7 Results: recipient status from message updates, replied tracker, totals, recipients list. Scenario: Totals. — TBD · 3h · 3.5 · totals test
- [ ] 3.8 Opt-out keywords → contact opt-in removed. — TBD · 2h · contacts (opt-in API) · keyword tests (en/ar)

## 4. Birthday rule

- [ ] 4.1 `PUT /birthday-rule` + `birthday_rule_daily` job. Scenarios: Birthday today, Already sent this year, 29 February, Disabled, Other business. — TBD · 3h · 3.5 · 5 tests (frozen clock)

## 5. Web

- [ ] 5.1 Templates tab: list, status chips, create form + WA preview. — TBD · 4h · 2.2 · Vitest form validation + preview
- [ ] 5.2 Broadcast wizard steps 1–3 (template, audience count, variable mapping preview). — TBD · 4h · 3.2 · Vitest step tests
- [ ] 5.3 Wizard steps 4–5 (test send, send now/schedule, over-limit warning). — TBD · 3h · 3.3, 3.4 · Vitest
- [ ] 5.4 Campaign list + detail (progress, totals, recipients table, cancel/resume). — TBD · 3h · 3.7 · Vitest
- [ ] 5.5 Birthday rule tab. — TBD · 2h · 4.1 · Vitest
- [ ] 5.6 E2E: create draft → test send → schedule → cancel. — TBD · 2h · 5.3 · Playwright

## 6. Manual

- [ ] 6.1 Real template approval on test WABA; real test send en + ar; save webhook fixtures. — TBD · 2h · 2.4, 3.3 · manual checklist
