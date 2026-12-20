# Spec Delta

## Purpose

Know when things break: errors, logs, uptime.

## ADDED Requirements

### Requirement: Error tracking
Unhandled errors in api, worker and web SHALL be sent to the error tracker with request id, without secrets or message bodies.

#### Scenario: API error
- **WHEN** an endpoint raises an unhandled exception
- **THEN** client gets `500 {"error":"internal_error","request_id":"…"}`; event in tracker with same request id

#### Scenario: No secrets
- **WHEN** error happens while handling a token or message
- **THEN** tracker event has no token, password, or message text

### Requirement: Structured logs
Every request and job SHALL log one JSON line: time, level, request_id/job_id, workspace_id, path/job, status, duration_ms.

#### Scenario: Request log
- **WHEN** any API request completes
- **THEN** one JSON log line with those fields

### Requirement: Uptime check
An external monitor SHALL call `/health` and alert when it fails.

#### Scenario: Down
- **WHEN** `/health` fails 2 checks in a row
- **THEN** alert sent to the team channel
