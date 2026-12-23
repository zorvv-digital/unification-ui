# Spec Delta

## Purpose

People decide when the AI replies, and always see why it doesn't.

## ADDED Requirements

### Requirement: Three switches
The AI SHALL reply only when the business, platform and chat switches are all on; each SHALL keep its own value.

#### Scenario: New business
- **WHEN** a business is created
- **THEN** the business switch is off; platforms and chats are on

#### Scenario: Higher switch off
- **WHEN** the chat switch is on and the business switch is off
- **THEN** no AI reply; the chat switch has a warning triangle that explains why

#### Scenario: Back on
- **WHEN** the business switch goes off and on
- **THEN** chats that were off stay off

#### Scenario: No late replies
- **WHEN** the AI is turned on with unanswered messages waiting
- **THEN** they get no AI reply; the next new message does

### Requirement: Who switches
Business and platform switches SHALL be admin-only; the chat switch SHALL be for the assignee or the admin.

#### Scenario: Unassigned chat
- **WHEN** a salesperson switches AI in an unassigned chat
- **THEN** `409 claim_required`

#### Scenario: Admin
- **WHEN** the admin switches AI in an unassigned chat
- **THEN** it works without claiming

#### Scenario: Not the assignee
- **WHEN** another salesperson switches it
- **THEN** `403`

### Requirement: Active hours
With active hours on, the AI SHALL reply only inside them and SHALL send the away message once per customer until the next active period.

#### Scenario: Outside
- **WHEN** a customer writes at 02:00, hours are 09:00–18:00, nobody replies
- **THEN** one away message naming 9:00

#### Scenario: Second message
- **WHEN** the same customer writes again at 02:10
- **THEN** no second away message

#### Scenario: Overnight
- **WHEN** hours are 22:00–06:00
- **THEN** 23:30 and 05:00 are inside, 07:00 is outside

#### Scenario: Doesn't say AI
- **WHEN** "Say it's an AI assistant" is off
- **THEN** the away message doesn't mention AI

### Requirement: Reason shown
Whenever the AI doesn't reply, the chat SHALL show the team the reason.

#### Scenario: Any closed gate
- **WHEN** a gate or check stops a reply
- **THEN** its text from design shows in the chat; the customer never sees it

### Requirement: Isolation
Controls SHALL affect only their own business.

#### Scenario: Other business
- **WHEN** A's owner changes a switch using B's id
- **THEN** `404`; B unchanged
