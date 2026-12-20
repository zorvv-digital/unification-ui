# Spec Delta

## Purpose

The AI decides when a human must take over; the chat is marked with a reason; the AI stays on but defers business decisions.

## ADDED Requirements

### Requirement: Handover tool
The agent SHALL hand over by calling `handover(reason_code, note)`; this creates an open handover for the conversation.

#### Scenario: Handover created
- **WHEN** agent calls `handover("ready_to_buy", "Wants 2 units, asks for discount")`
- **THEN** open `handovers` row; SSE `handover.created`; marker visible in inbox list

#### Scenario: Already open
- **WHEN** an open handover exists and agent calls handover again
- **THEN** no new row; note appended

### Requirement: Context injection
While a handover is open, every run SHALL include a handover note in the agent's context; AI stays on.

#### Scenario: Small talk after handover
- **WHEN** handover open, customer says "hi, thanks"
- **THEN** agent may reply briefly

#### Scenario: Business question after handover
- **WHEN** handover open, customer asks for a price change or order decision
- **THEN** agent replies that a team member will respond; no commitment

### Requirement: Resolve
A team member who can reply in the chat SHALL resolve the handover; marker disappears and context note stops.

#### Scenario: Resolved
- **WHEN** user calls resolve
- **THEN** `resolved_at`, `resolved_by` set; SSE `handover.resolved`

#### Scenario: Other business
- **WHEN** user of A resolves a handover in B
- **THEN** `404`
