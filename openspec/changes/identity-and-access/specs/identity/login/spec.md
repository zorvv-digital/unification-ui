# Spec Delta

## Purpose

Return to the app: login, current user, last-used business, switcher, password reset, logout.

## ADDED Requirements

### Requirement: Login methods
`/login` SHALL offer Google and email+password via Supabase.

#### Scenario: Email login
- **WHEN** correct email + password
- **THEN** session created; routed per "Landing after login"

#### Scenario: Wrong password
- **WHEN** wrong password or unknown email
- **THEN** one generic error "Email or password is incorrect"; no session

#### Scenario: Google login
- **WHEN** Google completed for an existing account
- **THEN** session created; routed per "Landing after login"

### Requirement: Current user
`GET /api/v1/me` SHALL return the user and every active business they belong to, with role and effective permissions.

#### Scenario: Member of two
- **WHEN** user with memberships in A and B calls `/me`
- **THEN** `200`; `workspaces` has A and B with role, permissions, `last_used_at`

#### Scenario: Only own memberships
- **WHEN** user calls `/me`
- **THEN** businesses without an active membership for the user never listed

#### Scenario: No token
- **WHEN** no valid token
- **THEN** `401`

### Requirement: Landing after login
After login the app SHALL open the last-used business.

#### Scenario: No business
- **WHEN** `workspaces` empty
- **THEN** `/signup/business`

#### Scenario: One business
- **WHEN** one business
- **THEN** its inbox

#### Scenario: Several
- **WHEN** several businesses
- **THEN** latest `last_used_at` (all null → oldest membership)

### Requirement: Business switcher
Top bar SHALL list the user's businesses; choosing one SHALL open it and record it as last used.

#### Scenario: Switch
- **WHEN** user picks B
- **THEN** B's inbox opens; B's `last_used_at` = now

#### Scenario: Switch to non-member
- **WHEN** `PUT /api/v1/me/current-workspace` with a business the user isn't a member of
- **THEN** `404`; nothing changed

### Requirement: Stay logged in
Session SHALL last until the user logs out.

#### Scenario: Return after days
- **WHEN** user returns after 30 days without logging out
- **THEN** still logged in (token refreshed silently)

#### Scenario: Logout
- **WHEN** user clicks Log out
- **THEN** session ended on this device; `/login`

### Requirement: Password reset
Forgot password SHALL use Supabase reset email returning to `/reset-password`.

#### Scenario: Request
- **WHEN** email submitted on `/forgot-password`
- **THEN** same confirmation whether or not the account exists

#### Scenario: Set new password
- **WHEN** valid link opened, new password ≥8 submitted
- **THEN** password updated; logged in; landing rules apply

#### Scenario: Expired link
- **WHEN** link expired or used
- **THEN** error + "Send a new link"
