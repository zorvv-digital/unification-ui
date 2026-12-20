# Spec Delta

## Purpose

One list of chats from all connected Meta channels, with filters and the handover marker.

## ADDED Requirements

### Requirement: Conversation list
`GET /api/v1/workspaces/{wid}/conversations` SHALL return the business's conversations, newest activity first, cursor-paginated.

#### Scenario: Mixed channels
- **WHEN** business has WhatsApp, Instagram and Messenger chats
- **THEN** one list; each item has `channel`, contact name, last message preview, `last_message_at`, `unread_count`, `assigned_to`, `ai_enabled`, `handover`

#### Scenario: Pagination
- **WHEN** 60 chats, `limit=50`
- **THEN** 50 items + `next_cursor`; second call returns 10, `next_cursor` null

### Requirement: Filters
The list SHALL filter by `channel`, `assigned` (`me`|`unassigned`|user id), `handover=true`, `unread=true`, `q` (contact name / message text).

#### Scenario: Handed over only
- **WHEN** `handover=true`
- **THEN** only chats with an active handover

#### Scenario: Unassigned
- **WHEN** `assigned=unassigned`
- **THEN** only chats with no assignee

### Requirement: Handover marker
Each list item SHALL show handover state and reason without opening the chat.

#### Scenario: Marker shown
- **WHEN** ai-agent-runtime set handover with reason "Wants bulk price"
- **THEN** item has `handover: {"reason": "Wants bulk price", "at": "..."}`

### Requirement: Read state
Opening a chat SHALL mark it read for that user only.

#### Scenario: Per-user unread
- **WHEN** user A opens a chat with 3 unread
- **THEN** A's `unread_count` = 0; user B's stays 3

### Requirement: R1 old chats
A salesperson with R1 off SHALL see only conversations created at or after their membership creation.

#### Scenario: R1 off
- **WHEN** chat created before salesperson joined, R1 off
- **THEN** not in list; detail returns `404`

### Requirement: R4 phone numbers
A user with R4 off SHALL NOT receive contact phone numbers.

#### Scenario: R4 off
- **WHEN** salesperson with R4 off lists chats
- **THEN** `contact.phone` is null in every item

### Requirement: Business isolation
Users SHALL only see conversations of businesses they belong to.

#### Scenario: Other business
- **WHEN** member of A requests B's conversation list or a B conversation id
- **THEN** `404`; no B data
