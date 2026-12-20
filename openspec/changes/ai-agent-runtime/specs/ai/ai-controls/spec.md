# Spec Delta

## Purpose

Switch AI replies off at account, platform or chat level; limit AI to active-hours windows.

## ADDED Requirements

### Requirement: Account switch
Admin SHALL turn AI on/off for the whole workspace.

#### Scenario: Account off
- **WHEN** admin sets account switch off
- **THEN** no AI replies in any chat; runs skipped `account_off`

#### Scenario: Non-admin
- **WHEN** a salesperson calls the account switch endpoint
- **THEN** `403`

### Requirement: Platform switch
Admin SHALL turn AI on/off per channel type (`whatsapp`, `instagram`, `messenger`).

#### Scenario: Platform off
- **WHEN** WhatsApp switch off
- **THEN** no AI replies on WhatsApp chats; Instagram unaffected

### Requirement: Chat switch
The assigned person or an admin SHALL turn AI on/off for one chat; unassigned chats MUST be claimed first.

#### Scenario: Assigned person
- **WHEN** assignee turns chat AI off
- **THEN** saved; runs in that chat skipped `chat_off`

#### Scenario: Not assignee
- **WHEN** a salesperson who is not the assignee tries
- **THEN** `403` `not_assignee`

#### Scenario: Unassigned
- **WHEN** a salesperson toggles an unassigned chat
- **THEN** `409` `claim_required`

#### Scenario: Live update
- **WHEN** any switch changes
- **THEN** SSE `ai_switch.changed` to that workspace only

### Requirement: Active hours
When active hours are enabled, the AI SHALL reply only inside the configured windows, in the workspace timezone.

#### Scenario: Inside window
- **WHEN** window Mon 18:00–09:00, message Mon 22:00 Asia/Dubai
- **THEN** AI replies

#### Scenario: Outside window
- **WHEN** message Mon 12:00
- **THEN** no reply; run skipped `outside_active_hours`

#### Scenario: Disabled
- **WHEN** active hours disabled
- **THEN** AI may reply any time (other gates permitting)

#### Scenario: Invalid window
- **WHEN** start equals end, or bad time format
- **THEN** `422`
