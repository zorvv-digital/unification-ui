# Spec Delta

## Purpose

Plans as data; each business has a subscription; code checks allowances by key, never plan names.

## ADDED Requirements

### Requirement: Plans are data
Plans and their entitlements SHALL live in tables; code SHALL reference entitlement keys only.

#### Scenario: New plan without code
- **WHEN** a plan row + entitlements inserted
- **THEN** it can be assigned and enforced with no code change

### Requirement: Subscription on signup
A new business SHALL get the default plan subscription.

#### Scenario: Signup
- **WHEN** business created
- **THEN** one active subscription with default plan, `ends_at` = start + plan trial days

### Requirement: Allowance check
`Entitlements.check(workspace_id, key, amount=1)` SHALL return allowed, limit, used.

#### Scenario: Flag off
- **WHEN** plan has `campaigns.enabled=false` and campaign create attempted
- **THEN** `403 {"error":"plan_limit","key":"campaigns.enabled"}`

#### Scenario: Limit reached
- **WHEN** `seats.max=3`, 3 active members+pending invites, new invite
- **THEN** `403 plan_limit` with `limit` 3, `used` 3

#### Scenario: Under limit
- **WHEN** used + amount ≤ limit
- **THEN** allowed

#### Scenario: Unlimited
- **WHEN** limit value null
- **THEN** always allowed

### Requirement: Human replies never blocked
Manual replies by people SHALL never be blocked by limits or expiry.

#### Scenario: AI cap reached
- **WHEN** `ai_replies.monthly` used up
- **THEN** AI stops replying; humans can still reply; owner banner shown

### Requirement: Expiry
When `ends_at` passes, the business SHALL be in expired mode until renewed.

#### Scenario: Expired
- **WHEN** now > `ends_at`
- **THEN** AI replies, campaigns, new channel connections blocked; inbox read + manual replies allowed; banner "Plan expired"

#### Scenario: Renewed
- **WHEN** platform admin sets new `ends_at` in future
- **THEN** all features back on next request

### Requirement: Entitlement isolation
Checks and usage SHALL be per business.

#### Scenario: Other business usage
- **WHEN** A uses all AI replies
- **THEN** B unaffected; B's `/plan` never shows A's usage
