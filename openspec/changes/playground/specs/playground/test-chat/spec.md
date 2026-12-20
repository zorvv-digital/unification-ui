# Spec Delta

## Purpose

Business plays the customer to test agent behaviour before going live.

## ADDED Requirements

### Requirement: Simulated conversation
Test chat SHALL run the sales agent with the chosen config version and real connectors, without sending to any channel.

#### Scenario: Test draft
- **WHEN** user sends "Price of iPhone 16?" in test chat, target `draft`
- **THEN** reply uses draft config + product catalog; nothing sent to Meta; no `conversations`/`messages` rows

#### Scenario: File send simulated
- **WHEN** agent calls `send_file` in test chat
- **THEN** file shown as attachment card; no channel call

#### Scenario: Handover simulated
- **WHEN** agent decides to hand over in test chat
- **THEN** test chat shows handover marker + reason; no inbox change

#### Scenario: Reset
- **WHEN** user clicks "New test"
- **THEN** new session; old messages not in agent context

#### Scenario: Channel simulation
- **WHEN** user picks channel `whatsapp` for the session
- **THEN** agent context says channel = whatsapp

### Requirement: Usage counted
Test chat LLM calls SHALL record token usage like live replies.

#### Scenario: Usage
- **WHEN** test reply generated
- **THEN** usage record with `source = playground`

### Requirement: Business isolation
Sessions SHALL be visible only inside their business.

#### Scenario: Other business session
- **WHEN** user of A requests session id of B
- **THEN** `404`
