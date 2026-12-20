# Spec Delta

## Purpose

Record who did what on sensitive actions; admins can review.

## ADDED Requirements

### Requirement: Record actions
`audit.record()` SHALL write one row in the same transaction as the action, for every action in the audited list.

#### Scenario: Recorded
- **WHEN** admin turns AI off for a platform
- **THEN** one `audit_log` row: actor, `ai.platform_toggled`, target, `{"from": true, "to": false}`

#### Scenario: Action rolled back
- **WHEN** the action's transaction fails
- **THEN** no audit row

### Requirement: View audit log
`GET /api/v1/workspaces/{id}/audit-log` SHALL list rows newest first, cursor-paged, filterable by action and actor.

#### Scenario: Admin views
- **WHEN** owner/admin requests the log
- **THEN** `200` with rows, `next_cursor`

#### Scenario: Salesperson
- **WHEN** a `sales` member requests the log
- **THEN** `403 forbidden`

#### Scenario: Other business
- **WHEN** admin of A requests B's log, not a member
- **THEN** `404`; no B rows
