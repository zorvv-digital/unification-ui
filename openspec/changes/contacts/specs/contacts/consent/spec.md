# Spec Delta

## Purpose

Only people who agreed get offers; others would report the number and Meta would limit it.

## ADDED Requirements

### Requirement: Agreed to offers
Each WhatsApp contact SHALL have "Agreed to offers", No by default.

#### Scenario: First message
- **WHEN** a new customer messages
- **THEN** it is No

#### Scenario: Salesperson switches on
- **WHEN** the customer agrees in chat and a salesperson switches it on
- **THEN** it is Yes; who and when are saved

#### Scenario: New contact ticked
- **WHEN** a contact is added with the box ticked
- **THEN** it is Yes

#### Scenario: STOP
- **WHEN** the customer sends "stop"
- **THEN** it becomes No

#### Scenario: STOP inside a sentence
- **WHEN** the customer writes "I'll stop by the shop"
- **THEN** unchanged

#### Scenario: Other business
- **WHEN** the customer sends STOP to A
- **THEN** the same person's contact in B is unchanged
