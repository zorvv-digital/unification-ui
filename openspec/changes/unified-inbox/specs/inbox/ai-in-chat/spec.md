# Spec Delta

## Purpose

The team always sees what the AI is doing in a chat, and why.

## ADDED Requirements

### Requirement: Reason shown
When the AI doesn't reply, the chat SHALL show the reason to the team only.

#### Scenario: Salesperson was replying
- **WHEN** the AI stayed quiet because a person replied
- **THEN** "AI didn't reply: a salesperson was replying."

### Requirement: Chat switch
The chat's AI switch SHALL be usable by the assigned person and the admin, and SHALL warn when a higher switch is off.

#### Scenario: Higher switch off
- **WHEN** AI is off for the whole business
- **THEN** a warning triangle shows next to the chat switch; hovering explains it

#### Scenario: Not claimed
- **WHEN** a salesperson opens an unassigned chat
- **THEN** the switch is disabled: "Claim this chat to change AI."; an admin can use it

### Requirement: Reply with AI
"Reply with AI" SHALL put a draft in the text box and SHALL NOT send it.

#### Scenario: Draft
- **WHEN** it is pressed
- **THEN** the draft appears for editing; nothing is sent until the person presses Send

#### Scenario: Draft fails
- **WHEN** the AI provider fails
- **THEN** a clear message shows; text already typed stays

### Requirement: Handover marker
A handed-over chat SHALL show the marker and reason in the list and in the chat, with Resolve.

#### Scenario: In the list
- **WHEN** the AI hands over as "ready to buy"
- **THEN** the row shows it without opening the chat

#### Scenario: Resolve
- **WHEN** a person presses Resolve
- **THEN** the marker disappears for everyone

#### Scenario: Other business
- **WHEN** a chat in A is handed over
- **THEN** no one in B sees it
