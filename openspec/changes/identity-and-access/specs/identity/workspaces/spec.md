# Spec Delta

## Purpose

A business holds all its data; one owner.

## ADDED Requirements

### Requirement: Create business
Creating a business SHALL make the caller its only owner, in one transaction.

#### Scenario: Created
- **WHEN** a logged-in user posts a valid name
- **THEN** `201`; one owner membership; timezone `Asia/Dubai`

#### Scenario: Double click
- **WHEN** the same request arrives twice within 60 s
- **THEN** one business exists

### Requirement: Business settings
The owner SHALL be able to change the business name and timezone.

#### Scenario: Change timezone
- **WHEN** the owner saves a valid timezone
- **THEN** it is used at once for active hours, reports and birthday sends

#### Scenario: Salesperson
- **WHEN** a salesperson saves business settings
- **THEN** `403`

### Requirement: Isolation
A user SHALL reach only businesses they are an active member of.

#### Scenario: Other business
- **WHEN** a member of A calls any endpoint with B's id
- **THEN** `404`; no B data
