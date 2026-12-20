# Spec Delta

## Purpose

Create WhatsApp message templates in our app and get them approved by Meta.

## ADDED Requirements

### Requirement: Create and submit template
`POST /api/v1/workspaces/{wid}/templates` SHALL validate the template and queue submission to Meta for the chosen WhatsApp account.

#### Scenario: Submitted
- **WHEN** admin posts name `eid_offer`, category `marketing`, language `en`, body `Hi {{1}}, 20% off this Eid`, example `["Ahmed"]`
- **THEN** `201` status `pending`; Meta returns template id; status stays `pending` until webhook

#### Scenario: Invalid body
- **WHEN** body has `{{2}}` without `{{1}}`, or no example values
- **THEN** `422`; nothing sent to Meta

#### Scenario: Name taken
- **WHEN** same name + language exists for that WhatsApp account
- **THEN** `409 template_exists`

### Requirement: Status sync
Template status webhooks SHALL update status: `pending` → `approved` | `rejected` (+ reason) | `paused` | `disabled`.

#### Scenario: Approved
- **WHEN** Meta sends APPROVED
- **THEN** status `approved`; usable in campaigns and inbox

#### Scenario: Rejected
- **WHEN** Meta sends REJECTED with reason
- **THEN** status `rejected`, `rejection_reason` shown in UI

### Requirement: Permission
Only admins and users with R6 SHALL create templates.

#### Scenario: R6 off
- **WHEN** salesperson with R6 off creates a template
- **THEN** `403 permission_denied`

### Requirement: Business isolation
Templates SHALL be visible and usable only within their business.

#### Scenario: Other business
- **WHEN** member of A requests B's template id
- **THEN** `404`
