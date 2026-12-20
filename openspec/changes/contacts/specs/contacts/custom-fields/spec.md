# Spec Delta

## Purpose

Business-defined contact fields (e.g. birthday) used by campaigns and AI.

## ADDED Requirements

### Requirement: Field definitions
Admin SHALL create, rename, delete fields of type `text`, `number`, `date`, `select`.

#### Scenario: Create
- **WHEN** `POST /contact-fields {"label":"Preferred brand","type":"select","options":["Apple","Samsung"]}`
- **THEN** `201`; key `preferred_brand`

#### Scenario: Duplicate key
- **WHEN** label produces an existing key
- **THEN** `409 field_exists`

### Requirement: Birthday seeded
Every new business SHALL get a `birthday` date field that cannot be deleted.

#### Scenario: Seeded
- **WHEN** business created
- **THEN** field `birthday` (date, system) exists

#### Scenario: Delete system field
- **WHEN** admin deletes `birthday`
- **THEN** `409 system_field`

### Requirement: Values validated
Field values SHALL match the field type.

#### Scenario: Bad date
- **WHEN** `PATCH /contacts/{id} {"fields":{"birthday":"31-02"}}`
- **THEN** `422`; nothing saved

### Requirement: Business isolation
Field definitions SHALL be per business.

#### Scenario: Other business field
- **WHEN** A edits B's field id
- **THEN** `404`
