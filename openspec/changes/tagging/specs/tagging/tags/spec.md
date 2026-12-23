# Spec Delta

## Purpose

Tags the business defines and the team uses.

## ADDED Requirements

### Requirement: Admin manages tags
Only the owner SHALL create, edit and delete tags; a business SHALL have at most 50.

#### Scenario: Defaults
- **WHEN** a business is created
- **THEN** it has 2–3 example category tags that can be removed

#### Scenario: Limit
- **WHEN** 50 tags exist and the owner adds one
- **THEN** `403 limit_reached` with the message in design

#### Scenario: Salesperson
- **WHEN** a salesperson creates a tag
- **THEN** `403`

#### Scenario: Delete
- **WHEN** a tag on 34 contacts is deleted
- **THEN** the confirm shows 34; after it, no contact has the tag

### Requirement: Team tags contacts
Any member SHALL add and remove tags on a contact; a contact SHALL hold several.

#### Scenario: Several
- **WHEN** a second tag is added
- **THEN** both show

### Requirement: Isolation
Tags SHALL be visible and usable only in their business.

#### Scenario: Foreign tag
- **WHEN** a member of A adds a tag id from B
- **THEN** `404`
