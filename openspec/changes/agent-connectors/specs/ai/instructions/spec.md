# Spec Delta

## Purpose

Plain-text instructions (FAQ, scenarios) used instead of RAG: agent sees name + description, reads the body when relevant.

## ADDED Requirements

### Requirement: Manage instructions
Admin or users with rule R7 SHALL create, edit, enable/disable and delete instructions.

#### Scenario: Create
- **WHEN** `POST /instructions {"name":"faq","description":"Answers about delivery, warranty, returns","body":"..."}`
- **THEN** `201`

#### Scenario: Duplicate name
- **WHEN** name already exists in workspace
- **THEN** `409` `name_taken`

#### Scenario: Too long
- **WHEN** description > 300 chars or body > 20 000 chars
- **THEN** `422`

### Requirement: Index in prompt
The runtime SHALL receive name + description of every enabled instruction; bodies MUST NOT be in the prompt by default.

#### Scenario: Index
- **WHEN** 3 enabled, 1 disabled instruction
- **THEN** index has 3 entries, no bodies

### Requirement: read_instruction tool
The agent SHALL read an enabled instruction's body by name.

#### Scenario: Read
- **WHEN** agent calls `read_instruction("faq")`
- **THEN** body returned

#### Scenario: Disabled or other business
- **WHEN** instruction disabled, or belongs to B
- **THEN** `not_found`
