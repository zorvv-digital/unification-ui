# Spec Delta

## Purpose

Tell the right person when a customer or channel needs them.

## ADDED Requirements

### Requirement: Four alerts
The system SHALL send alerts only for a handover, an assigned chat, a customer reply in your chat while the AI is off, and a disconnected channel.

#### Scenario: Handover, assigned
- **WHEN** the AI hands over a chat assigned to Ahmed
- **THEN** only Ahmed gets an alert, with the reason

#### Scenario: Handover, nobody assigned
- **WHEN** the chat is unassigned
- **THEN** everyone who can reply gets it

#### Scenario: Assigned to you
- **WHEN** someone assigns a chat to Ahmed
- **THEN** Ahmed gets an alert

#### Scenario: Reply while AI is off
- **WHEN** a customer writes in Ahmed's chat and the AI is off there
- **THEN** Ahmed gets an alert

#### Scenario: AI is handling it
- **WHEN** the AI is on and answering
- **THEN** no alert

#### Scenario: Channel disconnected
- **WHEN** WhatsApp disconnects
- **THEN** the admin gets one alert

### Requirement: Opens the right place
Tapping an alert SHALL open the related chat or page.

#### Scenario: Tap
- **WHEN** Ahmed taps the alert with the app closed
- **THEN** Sara's chat opens in the right business

### Requirement: Turning on
The app SHALL ask once per device after the first login and SHALL offer a switch and a test alert in My settings.

#### Scenario: Not now
- **WHEN** the person chooses "Not now"
- **THEN** they aren't asked again; settings still offers the switch

#### Scenario: One device
- **WHEN** alerts are turned off on the phone
- **THEN** the laptop still gets them

#### Scenario: Test alert
- **WHEN** "Send test alert" is pressed
- **THEN** that device gets one alert

#### Scenario: Blocked
- **WHEN** the browser blocks notifications
- **THEN** the message in design explains what to do

#### Scenario: iPhone
- **WHEN** the app is open in the iPhone browser, not from the Home Screen
- **THEN** the Home Screen guide shows instead of the question

### Requirement: Isolation
Alerts SHALL go only to active members of the business where the event happened.

#### Scenario: Other business
- **WHEN** a chat in A is handed over
- **THEN** members of only B get nothing

#### Scenario: Removed member
- **WHEN** a person was removed before the alert is sent
- **THEN** they get nothing
