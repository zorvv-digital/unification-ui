# Spec Delta

## Purpose

Our internal panel: all businesses, change plan, block/unblock.

## ADDED Requirements

### Requirement: Admin access
Only users with `is_platform_admin=true` SHALL access `/api/v1/admin/*` and `/admin`.

#### Scenario: Normal user
- **WHEN** a business owner (not platform admin) calls `GET /api/v1/admin/workspaces`
- **THEN** `404` (panel existence hidden)

#### Scenario: Platform admin
- **WHEN** platform admin calls it
- **THEN** `200` with businesses

### Requirement: Business list
Admin SHALL list all businesses with search and filters.

#### Scenario: Search
- **WHEN** `?q=noor`
- **THEN** businesses whose name or owner email contains "noor" (case-insensitive)

#### Scenario: Filter
- **WHEN** `?status=blocked` or `?plan=trial` or `?expired=true`
- **THEN** only matching businesses

### Requirement: Change plan
Admin SHALL set a business's plan and end date.

#### Scenario: Renew
- **WHEN** admin sets plan `standard`, `ends_at` 2027-12-31
- **THEN** old subscription ended; new active subscription; `set_by` = admin; audit entry; limits apply next request

#### Scenario: Past date
- **WHEN** `ends_at` in the past
- **THEN** `422`

### Requirement: Block and unblock
Admin SHALL block a business with a reason and unblock it.

#### Scenario: Block
- **WHEN** admin blocks A with reason "Meta policy violation"
- **THEN** `workspaces.status='blocked'`; A's business endpoints return `403 workspace_blocked`; AI, campaigns, outbound sends stop; incoming webhooks still stored; audit entry

#### Scenario: Member sees suspended
- **WHEN** member of blocked A opens app
- **THEN** "This business is suspended. Contact support." screen; switcher still works for other businesses

#### Scenario: Unblock
- **WHEN** admin unblocks A
- **THEN** status `active`; everything resumes next request; audit entry

### Requirement: Admin isolation of normal users
Blocking A SHALL NOT affect other businesses of the same users.

#### Scenario: Shared member
- **WHEN** S is member of A (blocked) and B
- **THEN** S uses B normally; A shows suspended
