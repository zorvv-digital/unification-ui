# Spec Delta

## Purpose

Receive, send and track messages.

## ADDED Requirements

### Requirement: Incoming messages
Each customer message SHALL be stored once in the right chat.

#### Scenario: First message
- **WHEN** a new customer writes
- **THEN** contact, chat and message exist and the list updates live

#### Scenario: Same event twice
- **WHEN** Meta delivers it twice
- **THEN** one message

#### Scenario: Image
- **WHEN** the customer sends an image
- **THEN** it is copied to our storage and shown

### Requirement: Sending
A person with permission SHALL send text, files and quoted replies, and SHALL see sent, delivered and read ticks.

#### Scenario: Quote
- **WHEN** a person replies to a specific message
- **THEN** the customer sees the quote where the platform supports it

#### Scenario: Ticks out of order
- **WHEN** "read" arrives before "delivered"
- **THEN** it stays "read"

#### Scenario: Failed
- **WHEN** Meta refuses the message
- **THEN** the cause and a Retry button show

#### Scenario: Not allowed
- **WHEN** a person without "Reply to customers" sends
- **THEN** `403`

### Requirement: Team notes
Notes SHALL be visible to the team and never sent to the customer.

#### Scenario: Note
- **WHEN** a person saves a note
- **THEN** it shows in the chat; nothing goes to Meta

### Requirement: Unsent text
Unsent text SHALL stay in its chat when switching chats.

#### Scenario: Switch and return
- **WHEN** a person types in chat A, opens B and returns to A
- **THEN** the text is still in A and not in B

### Requirement: Isolation
Sending SHALL work only in chats of the caller's business.

#### Scenario: Other business
- **WHEN** a member of A sends to a chat of B
- **THEN** `404`; nothing is sent
