# Spec Delta

## Purpose

Lets the browser show new messages and changes instantly, without refreshing, by streaming events from the backend over SSE.

## ADDED Requirements

### Requirement: Event stream for logged-in users
The API SHALL provide an SSE stream that a logged-in user's browser keeps open. Events published by the backend for the user's current business are delivered on it within 2 seconds.

#### Scenario: Event is delivered
- **WHEN** a user of business A has the stream open, and the backend publishes event `conversation.updated` for business A
- **THEN** the user's browser receives that event within 2 seconds

### Requirement: Events never cross businesses
An event published for one business SHALL only be delivered to streams of users currently working in that business.

#### Scenario: Other business doesn't receive it
- **WHEN** a user of business B has the stream open, and an event is published for business A
- **THEN** the business B user's stream receives nothing

### Requirement: Stream requires login
The stream SHALL reject requests without a valid login.

#### Scenario: Not logged in
- **WHEN** a request opens the stream without a valid session
- **THEN** the API responds `401` and opens no stream

### Requirement: Reconnect without losing state
If the connection drops, the browser SHALL reconnect automatically. After reconnecting, it reloads the data on screen, so no change is missed.

#### Scenario: Connection drops
- **WHEN** the stream disconnects, and a message arrives while it is disconnected
- **THEN** the browser reconnects automatically, and after reconnecting, the message is visible without a manual page refresh

### Requirement: Events published from the worker reach the browser
Events published by the background worker process SHALL be delivered the same way as events published by the API process.

#### Scenario: Worker publishes
- **WHEN** a background job publishes `message.created` for business A
- **THEN** connected business A users receive it within 2 seconds
