# Spec Delta

## Purpose

One owner per chat; owner or admin controls the chat-level AI switch.

## ADDED Requirements

### Requirement: Claim
`POST .../conversations/{cid}/claim` SHALL assign an unassigned chat to the caller.

#### Scenario: Claim unassigned
- **WHEN** chat unassigned, salesperson claims
- **THEN** `assigned_to` = caller; SSE `conversation.assigned`

#### Scenario: Already assigned
- **WHEN** chat assigned to someone else
- **THEN** `409 already_assigned`

#### Scenario: Race
- **WHEN** two users claim at the same moment
- **THEN** exactly one wins; other gets `409`

### Requirement: Assign to someone else
`PUT .../conversations/{cid}/assignee {"user_id"}` SHALL be allowed for admins and users with R3.

#### Scenario: R3 off
- **WHEN** salesperson with R3 off assigns to another user
- **THEN** `403 permission_denied`

#### Scenario: Non-member assignee
- **WHEN** target user not a member of the business
- **THEN** `422`

### Requirement: Unassign
`DELETE .../conversations/{cid}/assignee` SHALL be allowed for the assignee and admins.

#### Scenario: Assignee releases
- **WHEN** assignee unassigns
- **THEN** `assigned_to` null

### Requirement: Chat AI switch
`PUT .../conversations/{cid}/ai {"enabled": bool}` SHALL be allowed only for the assignee or an admin.

#### Scenario: Unassigned chat
- **WHEN** salesperson toggles AI on an unassigned chat
- **THEN** `409 claim_required`

#### Scenario: Not assignee
- **WHEN** salesperson toggles AI on a chat assigned to someone else
- **THEN** `403 permission_denied`

#### Scenario: Admin
- **WHEN** admin toggles any chat
- **THEN** `200`; `ai_enabled` updated; SSE `conversation.updated`

### Requirement: Business isolation
Assignment SHALL only target members of the same business.

#### Scenario: Cross-business claim
- **WHEN** member of A claims a B conversation id
- **THEN** `404`
