# Spec Delta

## Purpose

Named texts the AI opens when they fit the moment.

## ADDED Requirements

### Requirement: Manage instructions
Permitted members SHALL create instructions with a name, description and text, max 50.

#### Scenario: Created
- **WHEN** an "FAQ" instruction is saved
- **THEN** the AI sees its name and description from the next reply

#### Scenario: Limit
- **WHEN** 50 exist and one more is added
- **THEN** `403 limit_reached`

### Requirement: Read when relevant
The AI SHALL always see names and descriptions and SHALL read the full text only when it opens one.

#### Scenario: Relevant
- **WHEN** the customer asks about delivery and "FAQ" covers it
- **THEN** the AI reads "FAQ" and answers from it

#### Scenario: Not opened
- **WHEN** the customer says "hi"
- **THEN** no full text is in the prompt

#### Scenario: Other business
- **WHEN** an instruction belongs to B
- **THEN** A's AI never sees its name
