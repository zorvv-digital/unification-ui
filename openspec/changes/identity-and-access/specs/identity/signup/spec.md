# Spec Delta

## Purpose

Account creation via Supabase Auth (Google or email+password), before business creation.

## ADDED Requirements

### Requirement: Email signup
`/signup` SHALL sign up via Supabase with name, business name, email, password, Terms, then create the business and go to `/onboarding`.

#### Scenario: Success
- **WHEN** valid fields, new email, password ≥8, Terms ticked
- **THEN** Supabase account + business (caller owner) created; redirect `/onboarding`

#### Scenario: Short password
- **WHEN** password <8 chars
- **THEN** field error; no account

#### Scenario: Terms unticked
- **WHEN** submitted without Terms
- **THEN** error; no account

#### Scenario: Email exists
- **WHEN** email already has an account
- **THEN** no new account; "log in instead" shown

### Requirement: Google signup
`/signup` SHALL offer Google via Supabase. New Google users SHALL name their business on `/signup/business` before `/onboarding`.

#### Scenario: New Google user
- **WHEN** no account, Google completed
- **THEN** logged in → `/signup/business` → business created (owner) → `/onboarding`

#### Scenario: Existing member
- **WHEN** user with a business completes Google
- **THEN** nothing created; into their business

#### Scenario: Left before naming business
- **WHEN** new Google user leaves `/signup/business`, signs in later
- **THEN** `/signup/business` shown again

### Requirement: Same email same account
One email SHALL map to one account across login methods.

#### Scenario: Password user uses Google
- **WHEN** password user uses Google with same verified email
- **THEN** same account and business; one `users` row

### Requirement: Non-blocking verification
Unverified email SHALL NOT block use; banner shown until verified. Google = verified.

#### Scenario: Unverified
- **WHEN** email user not verified
- **THEN** app usable; banner with resend

#### Scenario: Google
- **WHEN** Google signup
- **THEN** no banner

### Requirement: Token check
Protected endpoints SHALL require a valid Supabase access token via `AuthProvider`.

#### Scenario: No token
- **WHEN** no token
- **THEN** `401`

#### Scenario: Bad token
- **WHEN** expired or not signed by our project
- **THEN** `401`

#### Scenario: First request
- **WHEN** valid token, no `users` row
- **THEN** row created (Supabase id, email, name); request continues
