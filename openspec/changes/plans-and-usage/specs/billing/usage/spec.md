# Spec Delta

## Purpose

Record every billable action from day one; show period totals.

## ADDED Requirements

### Requirement: Record usage
`record_usage(workspace_id, key, quantity, ref, idempotency_key)` SHALL append one event.

#### Scenario: AI reply recorded
- **WHEN** AI sends a reply
- **THEN** one `usage_events` row `ai_replies`, quantity 1, ref = message id

#### Scenario: Retry duplicate
- **WHEN** same idempotency key recorded twice (job retry)
- **THEN** one row

### Requirement: Period totals
Usage SHALL be summed per calendar month in Asia/Dubai for monthly keys.

#### Scenario: Month rollover
- **WHEN** new month starts (Asia/Dubai)
- **THEN** monthly `used` resets to 0; old events kept

### Requirement: Plan page
`GET /api/v1/workspaces/{id}/plan` SHALL return plan, dates, status, and each entitlement with limit and used.

#### Scenario: Owner views
- **WHEN** owner opens Settings → Plan
- **THEN** plan name, ends_at, each limit with used/limit bar

#### Scenario: Sales views
- **WHEN** salesperson calls it
- **THEN** `403` (needs `settings.manage`)

#### Scenario: Other business
- **WHEN** owner of A calls with B's id
- **THEN** `404`
