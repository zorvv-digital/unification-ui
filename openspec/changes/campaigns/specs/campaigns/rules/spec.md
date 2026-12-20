# Spec Delta

## Purpose

Automatic personalised sends based on contact data. v1: birthday rule.

## ADDED Requirements

### Requirement: Birthday rule
An enabled birthday rule SHALL send its approved template once per year to each opted-in contact whose birthday is today (business timezone), daily at the configured time.

#### Scenario: Birthday today
- **WHEN** rule enabled at 09:00, contact birthday = today, opt-in
- **THEN** one template message sent that day; recipient row recorded

#### Scenario: Already sent this year
- **WHEN** job reruns the same day (restart)
- **THEN** no second message

#### Scenario: 29 February
- **WHEN** birthday 29 Feb, non-leap year
- **THEN** sent on 28 Feb

#### Scenario: Disabled
- **WHEN** rule disabled
- **THEN** nothing sent

### Requirement: Business isolation
A rule SHALL only target its own business's contacts.

#### Scenario: Other business
- **WHEN** A's rule runs
- **THEN** no B contacts considered
