# Spec Delta

## Purpose

One generic rule set; the owner switches each rule per salesperson.

## ADDED Requirements

### Requirement: Per-person permissions
Each salesperson SHALL have their own switch for every key, starting from the defaults in design.

#### Scenario: Defaults
- **WHEN** a salesperson is invited without changes
- **THEN** R1, R2, R4 are on and everything else is off

#### Scenario: One of five
- **WHEN** the owner turns "View dashboard" on for one of five salespeople
- **THEN** only that person has it

#### Scenario: Works at once
- **WHEN** a permission is switched on
- **THEN** the person's next request is allowed without a new login

### Requirement: Enforcement
The API SHALL check permissions; the UI SHALL hide what the person can't use.

#### Scenario: Denied
- **WHEN** a person without `contacts.export` calls export
- **THEN** `403 forbidden` naming the permission

#### Scenario: Owner
- **WHEN** the caller is the owner
- **THEN** every permission is allowed

#### Scenario: Two businesses
- **WHEN** a person has campaigns on in A and off in B
- **THEN** allowed in A, `403` in B
