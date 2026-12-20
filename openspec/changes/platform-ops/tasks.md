# Tasks: platform-ops

Owner **TBD** (assigned later). Format: `owner · hours · depends · tests first`.

## 1. Database

- [ ] 1.1 Migration: `audit_log`, `push_subscriptions`, `notifications`, `notification_preferences`, `deletion_requests`. — TBD · 2h · setup-foundation 2.1, identity-and-access 2.1 · migration test

## 2. Audit log

- [ ] 2.1 `audit.record()` service (same session/tx). — TBD · 1h · 1.1 · tests: Recorded, Action rolled back
- [ ] 2.2 `GET /workspaces/{id}/audit-log` cursor + filters. — TBD · 2h · 2.1 · tests: Admin views, Salesperson, Other business

## 3. Push + notifications

- [ ] 3.1 `PushSender` port + pywebpush adapter + fake; VAPID settings. — TBD · 2h · setup-foundation 1.2 · tests: adapter with mocked HTTP (201, 410, 500)
- [ ] 3.2 Subscription + preference endpoints, VAPID key endpoint. — TBD · 2h · 1.1 · tests: Subscribe, Re-subscribe
- [ ] 3.3 `notify()` + `push.send` job (retry, dead device). — TBD · 3h · 3.1, setup-foundation 4.2 · tests: Preference off, Dead device, Push service down
- [ ] 3.4 Recipient rules helpers for handover/assigned (P5). — TBD · 2h · 3.3 · tests: Handover to assignee, Handover unassigned, Assigned to me
- [ ] 3.5 Notifications list + mark read + SSE `notification.created`. — TBD · 2h · 3.3, setup-foundation 5.2 · tests: Mark read, Other business, Other user

## 4. Data deletion

- [ ] 4.1 `POST /meta/data-deletion` signed_request verify + request row + enqueue; status endpoint. — TBD · 2h · 1.1 · tests: Valid request, Bad signature, Repeat
- [ ] 4.2 `data_deletion.process` job using contacts/meta services (fakes until ready). — TBD · 2h · 4.1 · tests: Completed, Isolation
- [ ] 4.3 Public `/data-deletion/status` page. — TBD · 1h · 4.1 · tests: Status page render

## 5. Monitoring

- [ ] 5.1 Request-id middleware, JSON logs (api + worker), `500 internal_error` handler. — TBD · 2h · setup-foundation 3.1 · tests: Request log, API error
- [ ] 5.2 Sentry init api/worker/web with scrubber. — TBD · 2h · 5.1 · tests: No secrets (scrubber unit test)
- [ ] 5.3 Retention cron `ops.retention`. — TBD · 1h · 1.1, setup-foundation 4.2 · tests: old rows deleted, recent kept

## 6. Web

- [ ] 6.1 Service worker push + click; subscribe flow + enable banner + iOS hint. — TBD · 3h · 3.2 · tests: Vitest for subscribe flow (mock PushManager)
- [ ] 6.2 Bell dropdown (list, badge, mark read, SSE). — TBD · 3h · 3.5 · tests: render states, SSE increments badge
- [ ] 6.3 Settings → Notifications toggles; Settings → Audit log table (admin). — TBD · 3h · 2.2, 3.2 · tests: render + hidden for sales

## 7. Manual + docs

- [ ] 7.1 Manual steps 1–5 (VAPID, Meta dashboard URLs, Sentry, uptime, device test). — TBD · 2h · 4.1, 5.2, 6.1 · manual checklist in README
- [ ] 7.2 Update notifications.md + modules.md dev status; docs link check. — TBD · 0.5h · all · none
