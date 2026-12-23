# Spec Delta

## Purpose

Our own panel to manage businesses.

## ADDED Requirements

### Requirement: Access
Only platform admins SHALL open the panel or its API.

#### Scenario: Business owner
- **WHEN** a normal business owner calls an admin endpoint
- **THEN** `404`

### Requirement: Businesses list
The panel SHALL list all businesses with owner, members, AI replies this month, channels and status, and SHALL NOT expose customer chats.

#### Scenario: Disconnected channel
- **WHEN** a business's WhatsApp is disconnected
- **THEN** its row shows a warning naming WhatsApp

#### Scenario: No chats
- **WHEN** any admin endpoint is called
- **THEN** the response has no message text and no customer contacts

### Requirement: Change limits
A platform admin SHALL change limits for one business.

#### Scenario: 20 to 40
- **WHEN** the member limit of A is set to 40
- **THEN** A can invite a 21st member at once; B stays at 20

### Requirement: Block and unblock
Blocking SHALL stop AI and campaigns and show the blocked message, without deleting data; unblocking SHALL bring everything back.

#### Scenario: Blocked
- **WHEN** a business is blocked
- **THEN** no AI reply or campaign is sent; members see "Your account is blocked. Contact us."

#### Scenario: Customer writes while blocked
- **WHEN** a customer messages a blocked business
- **THEN** the message is saved and visible after unblock; the AI doesn't answer it late

#### Scenario: Only that business
- **WHEN** A is blocked
- **THEN** B works normally
