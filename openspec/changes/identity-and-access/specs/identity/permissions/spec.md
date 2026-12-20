# Spec Delta

## Purpose

Roles = permission lists. Admin toggles R1–R9 per salesperson. Shared permission check for all changes.

## ADDED Requirements

### Requirement: Roles as data
A role SHALL be a named list of permission keys; a new role SHALL need no code.

#### Scenario: Seeded roles
- **WHEN** migrations run
- **THEN** system roles `owner` (all permissions) and `sales` (R1–R9 defaults) exist

### Requirement: Per-member rules
Each sales membership SHALL store R1–R9 with defaults R1 on, R2 on, R3 off, R4 on, R5 off, R6 off, R7 off, R8 off, R9 off.

#### Scenario: Defaults on invite
- **WHEN** salesperson invited without changes
- **THEN** effective permissions = defaults

#### Scenario: Admin toggles
- **WHEN** admin turns R6 on for S
- **THEN** S can manage campaigns on next request; no re-login

#### Scenario: Owner unaffected
- **WHEN** caller role `owner`
- **THEN** every permission allowed

### Requirement: Permission check
Endpoints SHALL use `require_permission(key)`; missing permission SHALL return `403`.

#### Scenario: Denied
- **WHEN** S (R5 off) calls contact export
- **THEN** `403 {"error":"forbidden","permission":"contacts.export"}`

#### Scenario: UI hides
- **WHEN** S lacks a permission
- **THEN** related buttons hidden (from `/me` permissions)

### Requirement: Permission isolation
Permissions SHALL be evaluated per business.

#### Scenario: Different rules per business
- **WHEN** S is sales in A (R6 on) and B (R6 off)
- **THEN** campaigns allowed in A, `403` in B
