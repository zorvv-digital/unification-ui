# Spec Delta

## Purpose

PDFs and images the AI can send.

## ADDED Requirements

### Requirement: Upload
Permitted members SHALL upload PDFs up to 25 MB and JPG/PNG up to 5 MB, max 200 files.

#### Scenario: Default name
- **WHEN** "Price list 2026.pdf" is uploaded
- **THEN** its name is "Price list 2026"

#### Scenario: Too big
- **WHEN** a 7 MB image is uploaded
- **THEN** refused; the message names the size and the limit

#### Scenario: Fake type
- **WHEN** a program renamed to .pdf is uploaded
- **THEN** refused

### Requirement: Inline rename
Clicking a file name SHALL make it editable in place.

#### Scenario: Rename
- **WHEN** the user clicks the name, types and presses Enter
- **THEN** the new name is saved without a dialog

#### Scenario: Cancel
- **WHEN** the user presses Esc
- **THEN** the old name stays

### Requirement: AI sends files
The AI SHALL send a file when asked for or relevant, and only files this business uploaded.

#### Scenario: Price list
- **WHEN** the customer asks for the price list and it is uploaded
- **THEN** the file is sent in the chat

#### Scenario: Doesn't exist
- **WHEN** no matching file exists
- **THEN** the AI says so and doesn't claim it sent one

#### Scenario: Other business
- **WHEN** a file id of B is used in A's chat
- **THEN** not found; nothing sent
