# Spec Delta

## Purpose

Meta data deletion callback (required by Meta).

## ADDED Requirements

### Requirement: Deletion callback
`POST /api/v1/meta/data-deletion` SHALL verify Meta's `signed_request` with the app secret, create a deletion request, and return `{url, confirmation_code}`.

#### Scenario: Valid request
- **WHEN** Meta posts a valid `signed_request` for user id X
- **THEN** `200` `{"url": ".../data-deletion/status?code=…", "confirmation_code": "…"}`; request row `pending`; deletion job enqueued

#### Scenario: Bad signature
- **WHEN** signature does not match
- **THEN** `400`; nothing stored

#### Scenario: Repeat
- **WHEN** same user id posts again while pending
- **THEN** same confirmation code returned

### Requirement: Process deletion
The deletion job SHALL delete or anonymise data linked to the Meta user id across all businesses and mark the request `completed`.

#### Scenario: Completed
- **WHEN** job runs for user id X
- **THEN** linked data removed/anonymised; status `completed`, `completed_at` set

#### Scenario: Status page
- **WHEN** anyone opens the status URL with the code
- **THEN** shows status only (no personal data)

#### Scenario: Isolation
- **WHEN** X has data in businesses A and B
- **THEN** both are processed; no other user's data touched
