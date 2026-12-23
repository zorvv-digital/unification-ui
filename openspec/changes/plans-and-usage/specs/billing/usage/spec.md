# Spec Delta

## Purpose

Record AI use to set prices later.

## ADDED Requirements

### Requirement: Record AI use
Every AI call SHALL be recorded once with business, kind, model and tokens.

#### Scenario: AI reply
- **WHEN** the AI replies to a customer
- **THEN** one usage event exists with its tokens

#### Scenario: Job retried
- **WHEN** the same job runs again
- **THEN** still one event

#### Scenario: Other business
- **WHEN** usage of A is counted
- **THEN** B's events are not included
