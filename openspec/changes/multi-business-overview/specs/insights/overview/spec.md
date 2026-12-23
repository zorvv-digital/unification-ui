# Spec Delta

## Purpose

Simple dashboard for one business.

## ADDED Requirements

### Requirement: Four numbers
The page SHALL show new leads, converted, AI replies and handovers for Today, 7 days or 30 days in the business timezone.

#### Scenario: Today
- **WHEN** 2 people messaged for the first time today and 1 yesterday (Dubai time)
- **THEN** New leads for Today is 2

#### Scenario: 7 days
- **WHEN** the user selects 7 days
- **THEN** New leads is 3

### Requirement: Needs attention now
The page SHALL show live counts of unread chats and chats waiting for a person, whatever period is chosen.

#### Scenario: Open
- **WHEN** the user presses Open next to "3 chats waiting for a person"
- **THEN** the inbox shows those 3 chats

#### Scenario: Live
- **WHEN** a handover is resolved
- **THEN** the number drops without a reload

### Requirement: Access
The owner SHALL always see the page; a salesperson only with "View dashboard".

#### Scenario: Off
- **WHEN** a salesperson without it opens the page
- **THEN** `403`; the menu doesn't show it

#### Scenario: On for one
- **WHEN** the owner turns it on for one of five
- **THEN** only that person sees the page

### Requirement: Isolation
Counts SHALL include only the current business.

#### Scenario: Other business
- **WHEN** a member of A asks for B's overview
- **THEN** `404`
