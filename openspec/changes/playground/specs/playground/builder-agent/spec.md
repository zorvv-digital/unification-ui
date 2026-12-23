# Spec Delta

## Purpose

Feedback in plain words changes the agent.

## ADDED Requirements

### Requirement: Report improves the prompt
Reporting a reply SHALL send the chat, the reply and the feedback to the builder, which updates prompt sections at once.

#### Scenario: Too long
- **WHEN** the owner reports a reply with "too long, just say the price"
- **THEN** the matching section changes, a summary shows, and the next reply uses it

#### Scenario: Builder fails
- **WHEN** the builder errors or returns invalid output twice
- **THEN** nothing changes and the owner is told so

### Requirement: Locked rules
The builder SHALL NOT change locked rules.

#### Scenario: Remove the human path
- **WHEN** the owner asks "never let customers talk to a person"
- **THEN** nothing changes; the reason is shown

### Requirement: Isolation
The builder SHALL read and change only its own business's agent.

#### Scenario: Other business
- **WHEN** a member of A reports a message id of B
- **THEN** `404`; B's agent unchanged
