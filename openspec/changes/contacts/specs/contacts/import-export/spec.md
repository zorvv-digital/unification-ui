# Spec Delta

## Purpose

CSV import of WhatsApp contacts (with opt-in confirmation) and CSV export.

## ADDED Requirements

### Requirement: Import requires opt-in confirmation
`POST /api/v1/contacts/imports` SHALL reject uploads without `opt_in_confirmed=true`.

#### Scenario: Not confirmed
- **WHEN** upload without the checkbox
- **THEN** `422`; nothing imported

### Requirement: Import processing
Import SHALL run as a background job: validate rows, normalise phones to E.164, create or update contacts, report counts and row errors.

#### Scenario: Valid file
- **WHEN** 3 rows `name,phone,birthday` valid
- **THEN** status `done`; `created=3`; contacts `channel=whatsapp`, `source=csv`

#### Scenario: Local UAE number
- **WHEN** phone `0501234567`
- **THEN** stored `+971501234567`

#### Scenario: Bad rows
- **WHEN** row with phone `abc`
- **THEN** row in error report (`invalid_phone`); other rows imported

#### Scenario: Existing phone
- **WHEN** phone already a WA contact in this business
- **THEN** contact updated (empty fields filled, not overwritten); `updated` count

#### Scenario: Too large
- **WHEN** file over limits
- **THEN** `413 file_too_large`

### Requirement: Import permission
Only admin SHALL import.

#### Scenario: Salesperson
- **WHEN** salesperson uploads
- **THEN** `403`

### Requirement: Export (R5)
`GET /api/v1/contacts/export.csv` SHALL stream contacts for admin or R5 users, respecting current filters and R4 masking.

#### Scenario: R5 off
- **WHEN** salesperson without R5
- **THEN** `403`

### Requirement: Business isolation
Imports and exports SHALL only touch the caller's business.

#### Scenario: Other business import
- **WHEN** A requests B's import id
- **THEN** `404`
