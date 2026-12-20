# Spec Delta

## Purpose

Lets developers, Docker and any future host check that the API is running and can reach its database.

## ADDED Requirements

### Requirement: Health check endpoint
The API SHALL expose `GET /health`, which needs no login. It returns the status of the API and of the database.

#### Scenario: Everything is working
- **WHEN** a client calls `GET /health` and the database is reachable
- **THEN** the API responds `200` with `{"status": "ok", "database": "ok"}`

#### Scenario: Database is down
- **WHEN** a client calls `GET /health` and the database cannot be reached
- **THEN** the API responds `503` with `{"status": "degraded", "database": "unreachable"}`

### Requirement: Health check reveals no secrets
The health response SHALL contain only status values, never configuration, versions of secrets, connection strings or error stack traces.

#### Scenario: Database error is hidden
- **WHEN** the database connection fails with an error message containing the host and user
- **THEN** the `/health` response body contains only the status fields and no part of that error message
