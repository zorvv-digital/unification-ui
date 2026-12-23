# Spec Delta

## Purpose

A birthday message that sends itself.

## ADDED Requirements

### Requirement: Set up by the owner
Only the owner SHALL set up the birthday offer: one approved template and a time; it SHALL be off by default.

#### Scenario: Default
- **WHEN** a business is new
- **THEN** the birthday offer is off

#### Scenario: Salesperson
- **WHEN** a salesperson with R6 changes it
- **THEN** `403`

### Requirement: Yearly send
When on, it SHALL send once a year, on the birthday at the set Dubai time, to WhatsApp contacts with a birthday saved who agreed to offers.

#### Scenario: Birthday today
- **WHEN** it is 10:00 on Sara's birthday and Sara agreed
- **THEN** Sara gets the template once

#### Scenario: Not agreed
- **WHEN** the contact didn't agree to offers
- **THEN** nothing is sent

#### Scenario: Job runs again
- **WHEN** the job runs again that day
- **THEN** no second message

#### Scenario: Other business
- **WHEN** Sara is also a contact of B, whose offer is off
- **THEN** only A sends
