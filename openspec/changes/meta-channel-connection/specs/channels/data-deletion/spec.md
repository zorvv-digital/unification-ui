# Spec Delta

## Purpose

Lets customers ask us to delete their data, as Meta requires.

## ADDED Requirements

### Requirement: Instructions page
`/data-deletion` SHALL be public and SHALL tell customers how to ask for deletion by email.

#### Scenario: Open without login
- **WHEN** anyone opens `/data-deletion`
- **THEN** the page shows the email address and what to include

### Requirement: Permanent deletion
The delete script SHALL permanently remove one customer's data in one business.

#### Scenario: Deleted
- **WHEN** we confirm the script for a contact
- **THEN** contact, chats, messages, files and tags are gone; other contacts and businesses are unchanged

#### Scenario: Not confirmed
- **WHEN** the person running it doesn't confirm
- **THEN** nothing is deleted
