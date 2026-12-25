# Spec Delta

## Purpose

The owner invites and manages the sales team.

## ADDED Requirements

### Requirement: Invite by email
The owner SHALL invite a person by email; the invite SHALL expire after 7 days and be resendable and cancellable.

#### Scenario: Invite
- **WHEN** the owner invites `sara@x.ae`
- **THEN** a pending invite is listed and an email is sent through Brevo

#### Scenario: Seats full
- **WHEN** the business is at its member limit
- **THEN** `403 limit_reached` with the message in design; no email

#### Scenario: Resend
- **WHEN** the owner resends
- **THEN** a new link works for 7 days; the old link stops working

#### Scenario: Cancelled or expired
- **WHEN** the person opens a cancelled or expired link
- **THEN** "This invitation is no longer valid. Ask your admin for a new one."

### Requirement: Accept with Google
An invite SHALL be accepted only by a Google sign-in with the invited email.

#### Scenario: Accepted
- **WHEN** the person signs in with the invited Google account
- **THEN** they join with the permissions set in the invite

#### Scenario: Wrong account
- **WHEN** they sign in with another email
- **THEN** `409 email_mismatch`; the message names both emails; not joined

### Requirement: Names for the team
Every member SHALL get the names of the active members, without emails or permissions.

#### Scenario: Names for the team
- **WHEN** a salesperson asks for the names
- **THEN** active members' ids and names are returned, no emails; removed people are missing

### Requirement: Remove and restore
Removing SHALL revoke access, unassign the person's chats and keep the record; restoring SHALL bring back permissions but not chats.

#### Scenario: Remove
- **WHEN** the owner removes Ahmed, who has 12 chats
- **THEN** the confirm says 12 chats become unassigned; after it, Ahmed's next request gets `404`

#### Scenario: Restore
- **WHEN** the owner restores Ahmed
- **THEN** old permissions return; the 12 chats stay as they are

#### Scenario: Owner
- **WHEN** someone tries to remove the owner
- **THEN** refused

### Requirement: Team isolation
Team endpoints SHALL touch only the caller's business.

#### Scenario: Member of another business
- **WHEN** A's owner removes a membership id from B
- **THEN** `404`; B unchanged
