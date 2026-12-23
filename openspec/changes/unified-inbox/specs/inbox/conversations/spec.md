# Spec Delta

## Purpose

All chats in one list, with what needs attention first in sight.

## ADDED Requirements

### Requirement: One inbox
The inbox SHALL list WhatsApp, Instagram and Messenger chats together, newest first, one chat per contact.

#### Scenario: Three channels
- **WHEN** customers write on all three
- **THEN** three chats are listed with their channel icon

#### Scenario: Old chats hidden
- **WHEN** a salesperson with "See old chats" (R1) off opens the inbox
- **THEN** chats from before they joined aren't listed and open as `404`

### Requirement: Filters
The list SHALL filter by channel, assigned person, unread, waiting for our reply, handed over, AI on/off, tags, WhatsApp 24 hours closed and date, and SHALL search.

#### Scenario: Combined
- **WHEN** Instagram and unread are chosen
- **THEN** only unread Instagram chats show

#### Scenario: Search
- **WHEN** the user searches a word from a message
- **THEN** that chat is found

### Requirement: Waiting badge
A chat SHALL show how long the customer has waited without our reply.

#### Scenario: Waiting
- **WHEN** the customer wrote 12 minutes ago and nobody replied
- **THEN** "Waiting 12 min"

#### Scenario: Replied
- **WHEN** a person or the AI replies
- **THEN** the badge disappears

#### Scenario: Marked done
- **WHEN** a person marks it done and the customer writes again
- **THEN** the badge starts again from the new message

#### Scenario: Note only
- **WHEN** a person adds a team note
- **THEN** the badge stays

### Requirement: Converted
A person SHALL be able to mark a chat as converted.

#### Scenario: Converted
- **WHEN** "Mark as converted" is pressed
- **THEN** the chat shows it and the overview counts it once

### Requirement: Isolation
Chats SHALL be visible only in their own business, in lists and live updates.

#### Scenario: Other business
- **WHEN** a member of A opens a chat of B
- **THEN** `404`; A receives no live events from B
