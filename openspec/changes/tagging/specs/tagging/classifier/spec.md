# Spec Delta

## Purpose

AI adds tags from the business's descriptions.

## ADDED Requirements

### Requirement: Automatic tags
After customer messages the classifier SHALL add matching tags only when confidence is high, marked as AI-added.

#### Scenario: Confident
- **WHEN** the customer asks for an iPhone 16 and "Phones" is described as smartphones
- **THEN** "Phones ✨" is added next to existing tags

#### Scenario: Not confident
- **WHEN** the customer only says "hi"
- **THEN** no change

#### Scenario: Burst
- **WHEN** five messages arrive within 20 s
- **THEN** one classifier run

### Requirement: People win
The classifier SHALL NOT re-add a tag a person removed from that contact and SHALL NOT remove tags.

#### Scenario: Removed by a person
- **WHEN** a person removed "Phones" and the customer asks about phones again
- **THEN** it is not added again

### Requirement: Switch
The owner SHALL be able to turn automatic tagging off; it is on by default.

#### Scenario: Off
- **WHEN** the switch is off
- **THEN** no classifier run; the team still tags by hand

#### Scenario: AI replies off
- **WHEN** AI replies are off but auto-tagging is on
- **THEN** tags are still added

### Requirement: Isolation
The classifier SHALL read only the contact's own business data.

#### Scenario: Tags of another business
- **WHEN** the LLM returns an id that isn't in this business
- **THEN** ignored
