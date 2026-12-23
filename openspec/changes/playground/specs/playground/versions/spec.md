# Spec Delta

## Purpose

Changes can always be undone.

## ADDED Requirements

### Requirement: Versions
Every change SHALL create a version; a member SHALL be able to save one and revert to any that still exists.

#### Scenario: Revert
- **WHEN** the owner reverts to version 5
- **THEN** the live agent uses version 5's text at once

#### Scenario: Save
- **WHEN** a version is saved
- **THEN** it is never deleted automatically

### Requirement: Cleanup
Unsaved versions SHALL be deleted after 30 days, except the current one, and the UI SHALL say so.

#### Scenario: Old and unsaved
- **WHEN** an unsaved version is 31 days old and not current
- **THEN** it is deleted

#### Scenario: Current
- **WHEN** the current version is 31 days old and unsaved
- **THEN** it stays

#### Scenario: Other business
- **WHEN** a member of A reverts to a version of B
- **THEN** `404`
