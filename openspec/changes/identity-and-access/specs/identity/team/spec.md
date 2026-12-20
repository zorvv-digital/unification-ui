# Spec Delta

## Purpose

Admin creates sales accounts (invite by email), lists and removes members.

## ADDED Requirements

### Requirement: Invite salesperson
Users with `members.manage` SHALL invite a person by name + email with role `sales` and R1–R9 settings.

#### Scenario: Invite new email
- **WHEN** admin invites `sara@x.ae` (no account)
- **THEN** `201`; invite pending; email sent; listed as "Invited"

#### Scenario: Invite existing account
- **WHEN** invited email already has an account
- **THEN** email sent; on accept, membership added to that same account

#### Scenario: Already member
- **WHEN** email is an active member
- **THEN** `409 already_member`

#### Scenario: Salesperson tries to invite
- **WHEN** caller lacks `members.manage`
- **THEN** `403 forbidden`

### Requirement: Accept invite
Invite link SHALL let the person set a password or use Google (same email), then join.

#### Scenario: Accept with password
- **WHEN** new person opens link, sets password ≥8
- **THEN** membership created with invite's role + rules; lands in that business

#### Scenario: Expired invite
- **WHEN** invite expired or revoked
- **THEN** "Invite expired, ask your admin"; no membership

### Requirement: Manage members
Admin SHALL list members, edit rules, resend/revoke invites, remove members.

#### Scenario: Remove member
- **WHEN** admin removes S
- **THEN** membership inactive; S's next request to that business `404`; S's assigned chats unassigned

#### Scenario: Cannot remove last owner
- **WHEN** removing the only owner
- **THEN** `409 last_owner`

### Requirement: Team isolation
Member and invite endpoints SHALL only touch the caller's business.

#### Scenario: Other business member
- **WHEN** admin of A calls `DELETE /api/v1/workspaces/{A}/members/{id}` with a membership id from B
- **THEN** `404`; B untouched
