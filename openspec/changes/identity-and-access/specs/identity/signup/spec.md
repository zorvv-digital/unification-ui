# Spec Delta

## Purpose

Anyone can sign up and create a business.

## ADDED Requirements

### Requirement: Signup methods
`/signup` SHALL offer Google and email + password (min 8 characters); the same email SHALL be the same account.

#### Scenario: Email signup
- **WHEN** valid full name, business name, email, password and Terms are submitted
- **THEN** account and business are created; the person is owner; `/onboarding` opens

#### Scenario: New Google user
- **WHEN** Google login finishes for a person with no business
- **THEN** `/signup/business` asks for the business name, then `/onboarding` opens

#### Scenario: Same email
- **WHEN** a password account's email signs in with Google
- **THEN** the same account opens; no second user row

#### Scenario: Short password
- **WHEN** password has 7 characters
- **THEN** a field error says at least 8 are needed; nothing is created

### Requirement: Verification does not block
An unverified user SHALL be able to use the app and SHALL see a reminder banner until verified.

#### Scenario: Unverified
- **WHEN** an email signup has not clicked the verification link
- **THEN** the app works and the banner shows "Verify your email. Resend"

#### Scenario: Google counts as verified
- **WHEN** the user signed up with Google
- **THEN** no banner
