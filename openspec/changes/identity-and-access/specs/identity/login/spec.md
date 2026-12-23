# Spec Delta

## Purpose

Return to the app and to the right business.

## ADDED Requirements

### Requirement: Login
`/login` SHALL accept Google and email + password and SHALL open the last-used business.

#### Scenario: Last-used business
- **WHEN** a member of A and B, last using B, logs in
- **THEN** B opens

#### Scenario: Wrong password
- **WHEN** email or password is wrong
- **THEN** "Email or password is incorrect."; no session

#### Scenario: No business
- **WHEN** the person has no active business
- **THEN** `/signup/business` opens

### Requirement: Business switcher
The top bar SHALL list only the user's active businesses and switch between them.

#### Scenario: Switch
- **WHEN** the user picks B
- **THEN** B opens and becomes last used

#### Scenario: Not a member
- **WHEN** `PUT /me/current-workspace` names a business the user isn't in
- **THEN** `404`; nothing changes

### Requirement: Session
A session SHALL last until logout, and logout SHALL end only the current device's session.

#### Scenario: Return after 30 days
- **WHEN** the user returns after 30 days
- **THEN** still logged in

#### Scenario: Logout on one device
- **WHEN** the user logs out on the phone
- **THEN** the laptop stays logged in

### Requirement: Password reset
Reset SHALL use the Supabase email and return to `/reset-password`.

#### Scenario: Unknown email
- **WHEN** an unknown email is submitted
- **THEN** the same confirmation is shown as for a known one

#### Scenario: Expired link
- **WHEN** the link is expired or used
- **THEN** an error with "Send a new link"
