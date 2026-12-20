# Spec Delta

## Purpose

Inbox events over the existing `/events` SSE stream (setup-foundation).

## ADDED Requirements

### Requirement: Inbox events
The system SHALL publish `message.created`, `message.updated`, `conversation.updated`, `conversation.assigned`, `conversation.handover` to the business's stream.

#### Scenario: New inbound message
- **WHEN** customer message stored
- **THEN** open inbox moves that chat to top within 2s; open chat shows the message

#### Scenario: Status tick
- **WHEN** outbound message becomes `read`
- **THEN** chat view shows read ticks without reload

### Requirement: Permission-filtered events
Events SHALL respect R1 and R4 for each recipient.

#### Scenario: R1 off
- **WHEN** new message in a chat created before the salesperson joined, R1 off
- **THEN** that salesperson's stream gets no event for it

### Requirement: Business isolation
Events SHALL only reach members of the event's business.

#### Scenario: Other business
- **WHEN** message arrives for business A
- **THEN** no event on any business B stream
