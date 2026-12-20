# Spec Delta

## Purpose

Record WhatsApp marketing opt-in/opt-out. Campaigns send only to `opted_in`.

## ADDED Requirements

### Requirement: Opt-in status
Each contact SHALL have `opt_in_status` (`unknown`|`opted_in`|`opted_out`); every change SHALL be logged with source and user.

#### Scenario: Manual opt-in
- **WHEN** member sets opted_in with source `manual`
- **THEN** status saved; consent event logged (who, when, source)

#### Scenario: Import opt-in
- **WHEN** CSV imported with opt-in confirmed
- **THEN** each new contact `opted_in`, source `csv_import`, import id logged

### Requirement: Opt-out by keyword
An inbound WhatsApp text equal to an opt-out keyword SHALL set `opted_out`.

#### Scenario: STOP
- **WHEN** customer sends "STOP" (case-insensitive, trimmed)
- **THEN** `opted_out`; event source `keyword`

#### Scenario: Not exact
- **WHEN** "please don't stop sending offers"
- **THEN** no change

### Requirement: Opted-out stays out
Import SHALL NOT change an `opted_out` contact back to `opted_in`.

#### Scenario: Re-import
- **WHEN** CSV contains an opted-out phone
- **THEN** status stays `opted_out`; row reported as `skipped_opted_out`

### Requirement: Business isolation
Consent SHALL be per business.

#### Scenario: Opt-out in A
- **WHEN** customer opts out at A
- **THEN** their contact at B unchanged
