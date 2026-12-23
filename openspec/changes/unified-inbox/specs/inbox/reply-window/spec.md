# Spec Delta

## Purpose

Follow Meta's time limits so the business's account isn't restricted.

## ADDED Requirements

### Requirement: First 24 hours
People and the AI SHALL be able to reply freely within 24 hours of the customer's last message; each new message SHALL restart the time.

#### Scenario: Restart
- **WHEN** the customer writes again after 3 days
- **THEN** free replies work for 24 hours from that message

### Requirement: Instagram and Messenger up to 7 days
Between 24 hours and 7 days only a person SHALL be able to reply, sent with the Human Agent tag.

#### Scenario: Person on day 3
- **WHEN** a person replies on day 3
- **THEN** it is sent with the tag; the chat had shown the days left

#### Scenario: AI on day 3
- **WHEN** the AI tries to send on day 3
- **THEN** refused with `window_closed`; nothing goes to Meta

#### Scenario: Day 8
- **WHEN** a person opens the chat on day 8
- **THEN** the text box is off with the message in design

### Requirement: WhatsApp after 24 hours
After 24 hours only an approved template SHALL be sendable on WhatsApp.

#### Scenario: Free text
- **WHEN** free text is sent after 24 hours
- **THEN** `409 window_closed`; "Choose template" is offered

#### Scenario: Template
- **WHEN** an approved template is chosen
- **THEN** it is sent

### Requirement: Check at send time
The window SHALL be checked again just before the message leaves.

#### Scenario: Closes in the queue
- **WHEN** the window ends while the message is queued
- **THEN** it fails with the reason; it isn't sent

#### Scenario: Two businesses
- **WHEN** the same customer writes to A only
- **THEN** B's window doesn't change
