# Spec Delta

## Purpose

Message templates, written in our app and approved by Meta.

## ADDED Requirements

### Requirement: Create and submit
Users with campaign permission SHALL write a template with text, automatic values, at most one image and one button, and submit it to Meta.

#### Scenario: Submitted
- **WHEN** a valid template is sent for approval
- **THEN** it shows "Waiting" and is posted to Meta by a job

#### Scenario: Automatic values
- **WHEN** the text contains the customer's name
- **THEN** each customer's own name is filled in; empty name uses the fallback

#### Scenario: No permission
- **WHEN** a salesperson without R6 creates a template
- **THEN** `403`

### Requirement: Approval status
The page SHALL show Waiting, Approved or Rejected with Meta's reason, and SHALL allow fixing and resending.

#### Scenario: Rejected
- **WHEN** Meta rejects the template
- **THEN** the reason is shown with "Fix and resend"

#### Scenario: Only approved can be used
- **WHEN** a campaign uses a template that isn't approved
- **THEN** `422 template_not_approved`

### Requirement: Isolation
Templates SHALL be visible only in their business.

#### Scenario: Other business
- **WHEN** a member of A opens a template of B
- **THEN** `404`
