# Spec Delta

## Purpose

Send one approved WhatsApp template to many opted-in contacts, now or scheduled, with results.

## ADDED Requirements

### Requirement: Create campaign
A campaign SHALL have a WhatsApp account, an approved template, an audience and a variable mapping; it starts as `draft`.

#### Scenario: Draft
- **WHEN** admin creates campaign with template `eid_offer`, audience tag `phones`, `{{1}}` → contact `name` fallback `there`
- **THEN** `201` status `draft`; `audience_count` returned

#### Scenario: Template not approved
- **WHEN** template status not `approved`
- **THEN** `422 template_not_approved`

### Requirement: Opt-in only
Recipients SHALL be limited to WhatsApp contacts with recorded opt-in and a phone number; others are excluded and counted.

#### Scenario: Excluded
- **WHEN** audience has 100 contacts, 10 without opt-in, 5 without phone
- **THEN** 85 recipients; `excluded: {"no_opt_in": 10, "no_phone": 5}`

#### Scenario: Opted out
- **WHEN** contact opted out after campaign was scheduled
- **THEN** skipped at send time, status `skipped`

### Requirement: Test send
`POST .../campaigns/{id}/test` SHALL send the rendered template to one chosen contact only.

#### Scenario: Test
- **WHEN** admin test-sends to own contact
- **THEN** one message sent; campaign stays `draft`; test result shown

### Requirement: Send now or schedule
A draft campaign SHALL be sent now or scheduled for a future time (business timezone); scheduled campaigns can be cancelled before they start.

#### Scenario: Scheduled
- **WHEN** scheduled for 2026-12-24 10:00 Asia/Dubai
- **THEN** status `scheduled`; sending starts within 1 min of that time

#### Scenario: Cancel
- **WHEN** cancelled before start
- **THEN** status `cancelled`; nothing sent

#### Scenario: Past time
- **WHEN** scheduled time in the past
- **THEN** `422`

### Requirement: Messaging limit
Sending SHALL respect the WhatsApp messaging limit and stop safely when Meta reports limits or quality problems.

#### Scenario: Over limit
- **WHEN** recipients exceed the account's remaining daily limit
- **THEN** UI warns before sending; recipients over the limit wait and continue in the next window

#### Scenario: Template paused
- **WHEN** Meta pauses the template mid-send
- **THEN** campaign `paused`; remaining recipients not sent; admin notified in UI

### Requirement: Results
Each recipient SHALL have a status (`pending`, `sent`, `delivered`, `read`, `replied`, `failed`, `skipped`); the campaign shows totals.

#### Scenario: Totals
- **WHEN** 85 sent, 80 delivered, 40 read, 6 replied, 5 failed
- **THEN** results show these counts; failed rows show Meta error

### Requirement: Permission
Only admins and users with R6 SHALL create, test, schedule or send campaigns.

#### Scenario: R6 off
- **WHEN** salesperson with R6 off sends
- **THEN** `403 permission_denied`

### Requirement: Business isolation
Audiences SHALL include only the campaign business's contacts.

#### Scenario: Other business contacts
- **WHEN** campaign in A uses a tag id from B
- **THEN** `422`; no B contacts included
