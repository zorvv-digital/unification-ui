# Spec Delta

## Purpose

Files (PDFs, images) the business uploads and the agent sends when instructions say so.

## ADDED Requirements

### Requirement: Upload files
Admin or users with rule R8 SHALL upload PDF/JPG/PNG files with a name and description.

#### Scenario: Upload
- **WHEN** PDF 2 MB, name "Brochure", description "Full product brochure"
- **THEN** `201`; stored; listed

#### Scenario: Too big / wrong type
- **WHEN** PDF over limit, or `.exe`
- **THEN** `422`; nothing stored

#### Scenario: No permission
- **WHEN** salesperson without R8 uploads
- **THEN** `403`

### Requirement: send_file tool
The agent SHALL send a library file to the current conversation by id or name.

#### Scenario: Sent
- **WHEN** agent calls `send_file("Brochure")`
- **THEN** inbox sends the file as a media message, `sender_type=ai`; tool returns ok

#### Scenario: Unknown file
- **WHEN** name not found
- **THEN** tool returns `not_found` with available file names; nothing sent

#### Scenario: Other business
- **WHEN** run of A calls `send_file(<B file id>)`
- **THEN** not found; nothing sent

### Requirement: Delete file
Deleting a file SHALL remove it from the library and storage; past sent messages keep their own copy.

#### Scenario: Deleted
- **WHEN** admin deletes "Brochure"
- **THEN** gone from list and tools; old chat messages still show the media
