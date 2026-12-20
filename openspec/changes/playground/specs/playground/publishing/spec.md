# Spec Delta

## Purpose

Live customers only see published config. Draft changes go live on Publish.

## ADDED Requirements

### Requirement: Draft and published
Each business agent SHALL have at most one draft and one published config version; live replies use published only.

#### Scenario: Draft not live
- **WHEN** draft edited, not published
- **THEN** live replies still use published version

#### Scenario: First draft
- **WHEN** business has no draft and builder makes a change
- **THEN** draft created as copy of published (or default config) + change

### Requirement: Publish
`POST /playground/publish` SHALL make the draft the new published version.

#### Scenario: Publish
- **WHEN** user with R7 publishes
- **THEN** new published version (number +1); previous kept as history; next live reply uses it

#### Scenario: Nothing to publish
- **WHEN** no draft or draft equals published
- **THEN** `409 nothing_to_publish`

#### Scenario: Concurrent edit
- **WHEN** publish sent with stale `draft_revision`
- **THEN** `409 draft_changed`; nothing published

### Requirement: History and restore
Users SHALL see past published versions and restore one as draft.

#### Scenario: Restore
- **WHEN** user restores version 3
- **THEN** draft = copy of v3; published unchanged until Publish

#### Scenario: Discard draft
- **WHEN** user discards draft
- **THEN** draft deleted; published unchanged

### Requirement: Business isolation
Versions SHALL belong to one business.

#### Scenario: Other business version
- **WHEN** user of A restores a version id of B
- **THEN** `404`
