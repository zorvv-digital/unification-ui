# Spec Delta

## Purpose

Business edits its sales agent by chatting with a builder agent. Builder changes the draft config only.

## ADDED Requirements

### Requirement: Builder edits draft
Builder agent SHALL apply changes from the business's message to the draft config via tools and reply with a summary of what changed.

#### Scenario: Change tone
- **WHEN** user with R7 sends "Reply in a friendly tone, Arabic if customer writes Arabic"
- **THEN** draft `config.persona` updated; reply lists changed fields; published config unchanged

#### Scenario: Add file rule
- **WHEN** user sends "Send the brochure first to new leads" and file `brochure.pdf` exists
- **THEN** draft `config.playbook.file_rules` gets rule referencing that file id

#### Scenario: Unknown file
- **WHEN** user references a file not in the files library
- **THEN** no rule added; builder asks to upload it first

#### Scenario: Question only
- **WHEN** user asks "What does my agent do when asked for a discount?"
- **THEN** builder answers from config; draft unchanged

### Requirement: Valid config only
Every builder write SHALL pass config schema validation before saving.

#### Scenario: Invalid change
- **WHEN** builder tool produces config failing schema
- **THEN** not saved; builder tells user it could not apply

### Requirement: Permission
Only owner/admin or users with R7 SHALL use the builder and playbook panel.

#### Scenario: No R7
- **WHEN** sales user without R7 calls `POST /playground/builder/messages`
- **THEN** `403`

### Requirement: Business isolation
Builder SHALL read/write only the caller's business config.

#### Scenario: Other business
- **WHEN** user of A calls builder endpoints with B's workspace id
- **THEN** `404`; B config unchanged
