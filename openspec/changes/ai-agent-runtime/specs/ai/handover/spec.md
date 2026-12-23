# Spec Delta

## Purpose

The AI brings in a person at the right moment and stays polite until they come.

## ADDED Requirements

### Requirement: Handover tool
The agent SHALL hand over by calling a tool with a reason type and a message.

#### Scenario: Asks for a person
- **WHEN** the customer writes "can I talk to someone?"
- **THEN** an immediate handover; the list shows the marker and reason; the team is alerted

#### Scenario: Stuck
- **WHEN** the AI can't find the answer
- **THEN** it first offers to connect the customer with the team

#### Scenario: Missing message
- **WHEN** the tool is called without a message
- **THEN** the schema rejects it

### Requirement: While handed over
A handover SHALL NOT switch the AI off; the agent SHALL answer safe questions and leave business decisions to the team.

#### Scenario: Says hi two days later
- **WHEN** the customer writes "hi" in a handed-over chat
- **THEN** the AI may reply; the handover stays open

#### Scenario: Asks for a discount
- **WHEN** the customer asks for a better price
- **THEN** the AI says the team will reply soon

### Requirement: Resolve
Resolve SHALL end the handover and return the chat to normal.

#### Scenario: Resolved
- **WHEN** a team member clicks Resolve
- **THEN** the marker disappears and the AI replies normally if its switches are on

#### Scenario: Other business
- **WHEN** a member of A resolves a chat of B
- **THEN** `404`
