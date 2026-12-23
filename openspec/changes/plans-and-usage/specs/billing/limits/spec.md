# Spec Delta

## Purpose

How much a business may add.

## ADDED Requirements

### Requirement: Standard plan
Every new business SHALL get the default plan with the limits in design; AI use SHALL have no limit.

#### Scenario: New business
- **WHEN** a business is created
- **THEN** its member limit is 20

#### Scenario: Heavy AI use
- **WHEN** a business has any number of AI replies
- **THEN** no limit stops the AI

### Requirement: Limit reached
Adding beyond a limit SHALL be refused with a message that says the limit and what to do.

#### Scenario: Member 21
- **WHEN** a business with 20 members invites one more
- **THEN** `403 limit_reached` with the message in design

#### Scenario: Two at once
- **WHEN** one place is left and two adds arrive together
- **THEN** exactly one succeeds

### Requirement: Per-business limit
A limit SHALL be changeable for one business without a code change.

#### Scenario: Raised
- **WHEN** A's member limit is set to 40
- **THEN** A can have 40; B still 20
