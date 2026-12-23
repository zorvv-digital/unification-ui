# Spec Delta

## Purpose

Extra details per contact, the same set for the whole business.

## ADDED Requirements

### Requirement: Admin defines fields
Only the owner SHALL create, rename and delete custom fields, max 10 besides birthday; every member SHALL be able to fill in values.

#### Scenario: Created
- **WHEN** the owner adds "City"
- **THEN** it shows on every contact

#### Scenario: Eleventh field
- **WHEN** 10 fields exist and the owner adds one
- **THEN** `403 limit_reached` with the message in design

#### Scenario: Salesperson
- **WHEN** a salesperson tries to add a field
- **THEN** `403`; the UI shows no "add field"

#### Scenario: Rename
- **WHEN** "City" is renamed to "Emirate"
- **THEN** existing values stay

#### Scenario: Other business
- **WHEN** A's owner edits a field of B
- **THEN** `404`
