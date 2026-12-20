# Spec Delta

## Purpose

Playbook = stages, sales rules and file rules the agent follows, stored in agent config.

## ADDED Requirements

### Requirement: Playbook structure
Config SHALL hold `playbook.stages`, `playbook.sales_rules`, `playbook.file_rules`, editable via builder and via the playbook panel.

#### Scenario: Edit stages in panel
- **WHEN** user with R7 reorders stages and saves
- **THEN** draft `playbook.stages` in new order

#### Scenario: Stage handover
- **WHEN** stage has `handover: true` and agent judges chat reached it
- **THEN** agent hands over (runtime behaviour in `ai-agent-runtime`)

### Requirement: Generic sales rules
New businesses SHALL get a fixed catalogue of generic sales rules, each toggled on/off by admin.

#### Scenario: Defaults
- **WHEN** business created
- **THEN** default config has every catalogue rule with its default on/off

#### Scenario: Toggle
- **WHEN** admin turns "Never promise discounts" off
- **THEN** draft rule `enabled=false`; rule text not in prompt after publish

### Requirement: File rules
File rules SHALL reference files-library ids; prompt shows file name + when to send.

#### Scenario: File deleted
- **WHEN** a referenced file is deleted
- **THEN** rule marked `broken`; panel warns; rule skipped in prompt

### Requirement: Business isolation
Playbook SHALL reference only own business's files.

#### Scenario: Foreign file id
- **WHEN** user of A saves file rule with B's file id
- **THEN** `422 unknown_file`
