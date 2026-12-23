# Spec Delta

## Purpose

One person handles a chat, so two people don't answer the same customer.

## ADDED Requirements

### Requirement: Claim and assign
Any member SHALL claim an unassigned chat; only the admin or a person with "Assign a chat to someone else" SHALL assign others.

#### Scenario: Claim
- **WHEN** a salesperson claims an unassigned chat
- **THEN** it is theirs and everyone sees it

#### Scenario: Two at once
- **WHEN** two people claim at the same moment
- **THEN** one gets it; the other sees who took it

#### Scenario: Not allowed
- **WHEN** a salesperson without the permission assigns someone else
- **THEN** `403`

#### Scenario: Release
- **WHEN** the assigned person releases the chat
- **THEN** it is unassigned

### Requirement: Removed member
Removing a member SHALL unassign all their chats.

#### Scenario: Removed
- **WHEN** a member with 12 chats is removed
- **THEN** 12 chats are unassigned; their AI switches don't change

### Requirement: Isolation
Chats SHALL be assignable only to active members of the same business.

#### Scenario: Member of another business
- **WHEN** a chat of A is assigned to a member of B
- **THEN** refused; nothing changes
