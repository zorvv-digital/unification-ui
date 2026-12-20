# Spec Delta

## Purpose

Create a business (workspace); creator = owner. All business data belongs to a workspace.

## ADDED Requirements

### Requirement: Create business
`POST /api/v1/workspaces` SHALL create the business + owner membership in one transaction.

#### Scenario: Created
- **WHEN** logged in, `{"name": "Al Noor Mobiles"}`
- **THEN** `201` with id, name, role `owner`; one owner membership

#### Scenario: Bad name
- **WHEN** name empty or over max length
- **THEN** `422`; nothing created

#### Scenario: No login
- **WHEN** no valid token
- **THEN** `401`; nothing created

#### Scenario: Double submit
- **WHEN** same user submits twice quickly
- **THEN** one business

### Requirement: Business isolation
Users SHALL access only businesses they are members of.

#### Scenario: Other business
- **WHEN** owner of A calls a business endpoint with B's id, not a member
- **THEN** `404`; no B data
