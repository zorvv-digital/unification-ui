# Spec Delta

## Purpose

One card per business the user belongs to, showing what needs attention.

## ADDED Requirements

### Requirement: Overview cards
`GET /api/v1/overview` SHALL return one card per membership of the caller with `unread_chats`, `handover_waiting`, `new_leads_today`.

#### Scenario: Two businesses
- **WHEN** user is a member of A and B
- **THEN** `200` with 2 cards, each with its own counts

#### Scenario: Counts correct
- **WHEN** A has 3 conversations with unread messages, 1 handed-over chat waiting, 2 contacts created today (business timezone)
- **THEN** card A = `unread_chats 3`, `handover_waiting 1`, `new_leads_today 2`

#### Scenario: Today uses business timezone
- **WHEN** a contact is created at 2026-12-21 22:30 UTC and the business timezone is Asia/Dubai
- **THEN** it counts for 2026-12-22, not 2026-12-21

#### Scenario: No login
- **WHEN** no valid token
- **THEN** `401`

### Requirement: Overview isolation
Cards SHALL include only businesses the caller is a member of.

#### Scenario: Not a member
- **WHEN** user is a member of A only and B exists with chats
- **THEN** response has card A only; no B name or counts

### Requirement: Open business from card
Clicking a card SHALL switch to that business and open its inbox.

#### Scenario: Card click
- **WHEN** user clicks card B on `/overview`
- **THEN** current business = B, `memberships.last_used_at` for B updated, inbox of B shown
