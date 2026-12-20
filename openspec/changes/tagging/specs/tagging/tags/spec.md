# Spec Delta

## Purpose

Product/category tags per business; manual tagging; filtering.

## ADDED Requirements

### Requirement: Tag definitions
Admins SHALL create, edit and delete tags with a name and plain-language description.

#### Scenario: Create
- **WHEN** admin posts `{"name":"iPhone 16","description":"Customer asks about iPhone 16 models or prices"}`
- **THEN** `201`; tag listed

#### Scenario: Duplicate name
- **WHEN** name equals an existing tag (case-insensitive)
- **THEN** `409 tag_exists`

#### Scenario: Delete
- **WHEN** admin deletes a tag
- **THEN** tag removed from all contacts

#### Scenario: Not admin
- **WHEN** sales user creates/edits/deletes a tag
- **THEN** `403`

### Requirement: Default tags
New businesses SHALL start with 3 example tags: Electronics, Fashion, Home, each with a description.

#### Scenario: New business
- **WHEN** business created
- **THEN** 3 tags exist with `is_default=true`

#### Scenario: Remove default
- **WHEN** admin deletes "Fashion"
- **THEN** gone; not recreated

### Requirement: Manual tagging
Members SHALL add and remove tags on a contact.

#### Scenario: Add
- **WHEN** member adds "Electronics" to contact
- **THEN** `contact_tags` row `source=user`; SSE `contact.tags_changed`

#### Scenario: Remove AI tag
- **WHEN** member removes an AI-added tag
- **THEN** removed; classifier will not re-add it to this contact

### Requirement: Filter
Inbox list SHALL filter by one or more tags.

#### Scenario: Filter
- **WHEN** list requested with `tag_ids=A,B`
- **THEN** only chats whose contact has A or B

### Requirement: Business isolation
Tags SHALL be visible and usable only inside their business.

#### Scenario: Foreign tag
- **WHEN** user of A adds B's tag id to A's contact, or lists B's tags
- **THEN** `404`
