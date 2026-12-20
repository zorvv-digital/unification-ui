# Spec Delta

## Purpose

Basic counts per business: leads, conversions, AI replies, handovers.

## ADDED Requirements

### Requirement: Basic report
`GET /api/v1/workspaces/{id}/reports?from=&to=` SHALL return `leads`, `conversions`, `ai_replies`, `handovers` for the date range (inclusive, business timezone), total and per channel.

#### Scenario: Counts
- **WHEN** range has 10 new contacts, 2 converted conversations, 40 AI messages, 3 handovers
- **THEN** `200` with `leads 10`, `conversions 2`, `ai_replies 40`, `handovers 3`

#### Scenario: Per channel
- **WHEN** 6 leads came via WhatsApp, 4 via Instagram
- **THEN** `by_channel.whatsapp.leads 6`, `by_channel.instagram.leads 4`, `by_channel.messenger.leads 0`

#### Scenario: Bad range
- **WHEN** `from` after `to`, or range over 366 days
- **THEN** `422 validation_error`

#### Scenario: Default range
- **WHEN** no `from`/`to`
- **THEN** last 7 days including today

### Requirement: Report access
Only members allowed to see reports SHALL see them.

#### Scenario: Salesperson
- **WHEN** a member with role `sales` calls reports
- **THEN** `403 forbidden`

### Requirement: Report isolation
Reports SHALL include only the requested business's data.

#### Scenario: Other business
- **WHEN** owner of A calls reports with B's id, not a member
- **THEN** `404`; no B data
