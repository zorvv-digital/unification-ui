# Spec Delta

## Purpose

One template sent to many WhatsApp customers who agreed.

## ADDED Requirements

### Requirement: Platforms
Campaigns SHALL be WhatsApp only; Instagram and Messenger SHALL be shown greyed out with the reason.

#### Scenario: Instagram
- **WHEN** the user hovers over Instagram
- **THEN** the reason from design is shown and it can't be selected

### Requirement: Audience
A campaign SHALL go to a tag or all WhatsApp contacts, and only to people who agreed to offers.

#### Scenario: Counts
- **WHEN** a tag has 34 WhatsApp contacts, 21 agreed
- **THEN** both numbers are shown and 21 receive it

#### Scenario: STOP before sending
- **WHEN** a person sends STOP after the campaign was scheduled
- **THEN** they don't receive it

#### Scenario: Nobody agreed
- **WHEN** no selected contact agreed
- **THEN** `422 empty_audience` with the message in design

### Requirement: Draft and test
An unfinished campaign SHALL be kept as a draft, and a test SHALL go to one person.

#### Scenario: Draft
- **WHEN** the user leaves at step 2
- **THEN** the draft can be continued later

#### Scenario: Test send
- **WHEN** a test is sent
- **THEN** only the chosen person gets it; the campaign stays a draft

### Requirement: Send, schedule, cancel, stop
A campaign SHALL be sent now or scheduled; it SHALL be editable and cancellable until sending starts and stoppable after.

#### Scenario: Cancel
- **WHEN** a scheduled campaign is cancelled
- **THEN** it becomes a draft and nothing is sent

#### Scenario: Edit too late
- **WHEN** sending has started and someone edits
- **THEN** `409 already_started`

#### Scenario: Stop
- **WHEN** Stop is pressed after 12 of 21
- **THEN** the remaining 9 are not sent; the message says so

#### Scenario: Restart
- **WHEN** the backend restarts while sending
- **THEN** sending continues and nobody gets it twice

### Requirement: Results and reuse
Each campaign SHALL show sent, delivered, read, replied and failed, and SHALL allow duplicate and retry failed.

#### Scenario: Retry failed
- **WHEN** 3 of 21 failed and Retry is pressed
- **THEN** only those 3 are sent again

#### Scenario: Duplicate
- **WHEN** an old campaign is duplicated
- **THEN** a new draft has the same template and audience

### Requirement: Isolation
Campaigns SHALL use only their own business's contacts, tags and templates.

#### Scenario: Foreign tag
- **WHEN** a campaign in A uses a tag of B
- **THEN** `404`
