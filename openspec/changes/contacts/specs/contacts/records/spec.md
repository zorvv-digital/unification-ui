# Spec Delta

## Purpose

One record per customer per channel.

## ADDED Requirements

### Requirement: Contacts come from channels
A customer's first message SHALL create one contact with our own ID; the same person on two channels SHALL be two contacts.

#### Scenario: New customer
- **WHEN** an unknown Instagram user messages
- **THEN** one Instagram contact exists; phone is empty

#### Scenario: Known customer
- **WHEN** a known customer messages again
- **THEN** no new contact; last message time updated

#### Scenario: Parallel first messages
- **WHEN** two first messages are processed at once
- **THEN** one contact

#### Scenario: WhatsApp without a phone
- **WHEN** Meta sends only a BSUID
- **THEN** the contact is created without a phone

### Requirement: Contacts page
The page SHALL list contacts with search by name or phone and filters by channel and tag.

#### Scenario: Search
- **WHEN** the user searches "Sar"
- **THEN** Sara is listed

#### Scenario: Phone hidden
- **WHEN** a salesperson has "See customer phone numbers" off
- **THEN** the phone is masked everywhere, including export

### Requirement: New contact
The team SHALL add WhatsApp contacts one at a time with name, phone and an "agreed" box.

#### Scenario: Added
- **WHEN** a valid new number is saved
- **THEN** the contact exists and the first message can only be a template

#### Scenario: Already saved
- **WHEN** the number belongs to an existing contact
- **THEN** `409 contact_exists`; the message names that contact

### Requirement: Delete hides
Deleting SHALL hide the contact and chat without erasing them; a new customer message SHALL bring both back.

#### Scenario: Returns
- **WHEN** a deleted customer messages again
- **THEN** the same contact and chat, with history, are visible again

#### Scenario: Not allowed
- **WHEN** a salesperson without "Delete contacts" deletes
- **THEN** `403`; nothing hidden

### Requirement: Isolation
Contact endpoints SHALL return only the caller's business data.

#### Scenario: Other business
- **WHEN** a member of A opens a contact of B
- **THEN** `404`
