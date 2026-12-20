# Spec Delta

## Purpose

Saved answers inserted into the composer with a click.

## ADDED Requirements

### Requirement: Manage quick replies
Admins SHALL create, edit and delete business-wide quick replies (`title`, `body`, optional `shortcut`).

#### Scenario: Create
- **WHEN** admin posts `{"title":"Location","body":"We are in Deira...","shortcut":"loc"}`
- **THEN** `201`; visible to all members

#### Scenario: Duplicate shortcut
- **WHEN** shortcut already used in the business
- **THEN** `409 shortcut_taken`

#### Scenario: Salesperson edits
- **WHEN** salesperson tries to create/edit/delete
- **THEN** `403 permission_denied`

### Requirement: Insert
Typing `/` in the composer SHALL list quick replies filtered by title/shortcut; selecting inserts `body` into the composer (editable, not auto-sent).

#### Scenario: Insert
- **WHEN** user types `/loc` and picks "Location"
- **THEN** composer text = body; nothing sent until Send

### Requirement: Business isolation
Quick replies SHALL be visible only within their business.

#### Scenario: Other business
- **WHEN** member of A lists quick replies
- **THEN** none from B
