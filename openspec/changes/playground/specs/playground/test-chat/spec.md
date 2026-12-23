# Spec Delta

## Purpose

Talk to the current agent before customers do.

## ADDED Requirements

### Requirement: Chat with the agent
The playground SHALL answer with the agent's current prompt and knowledge and SHALL send nothing to customers.

#### Scenario: AI is off
- **WHEN** the business switch is off
- **THEN** the playground still replies

#### Scenario: File
- **WHEN** the agent sends a file
- **THEN** it shows as a card; no channel message

### Requirement: Access
Only the admin and members with R7 SHALL use the playground, in their own business.

#### Scenario: No permission
- **WHEN** a salesperson without R7 opens it
- **THEN** `403`; the menu item is hidden

#### Scenario: Other business
- **WHEN** a member of A calls B's playground
- **THEN** `404`
