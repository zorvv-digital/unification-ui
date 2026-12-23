# Spec Delta

## Purpose

Saved answers, inserted with a click.

## ADDED Requirements

### Requirement: Quick replies
The team SHALL insert a saved answer into the text box with a click; it SHALL NOT be sent by itself.

#### Scenario: Insert
- **WHEN** a person picks "Delivery times"
- **THEN** its text is in the box, still editable

#### Scenario: Other business
- **WHEN** a member of A requests a quick reply of B
- **THEN** `404`
