# Spec Delta

## Purpose

PWA push + in-app list for handover and assignment events.

## ADDED Requirements

### Requirement: Subscribe device
`POST /api/v1/push/subscriptions` SHALL store a Web Push subscription for the caller; same endpoint = update, not duplicate.

#### Scenario: Subscribe
- **WHEN** browser sends `{endpoint, keys}` after permission granted
- **THEN** `201`; one row for that endpoint

#### Scenario: Re-subscribe
- **WHEN** same endpoint sent again
- **THEN** `200`; still one row

### Requirement: Notify on events
`notify()` SHALL create a notification row per recipient and enqueue a push job per subscribed device, within 1 job run.

#### Scenario: Handover to assignee
- **WHEN** AI hands over an assigned chat
- **THEN** assignee gets notification `chat_handover` + push with contact name and reason

#### Scenario: Handover unassigned
- **WHEN** AI hands over an unassigned chat
- **THEN** every member of that business gets the notification

#### Scenario: Assigned to me
- **WHEN** a chat is assigned to user U by someone else
- **THEN** U gets `chat_assigned`; the assigner gets nothing

#### Scenario: Preference off
- **WHEN** U turned off push for `chat_assigned`
- **THEN** in-app row created, no push sent

#### Scenario: Dead device
- **WHEN** push service returns 404/410
- **THEN** that subscription is deleted; no retry

#### Scenario: Push service down
- **WHEN** push service returns 5xx
- **THEN** job retried (3 attempts), then marked failed

### Requirement: In-app list
`GET /api/v1/workspaces/{id}/notifications` SHALL return the caller's notifications for that business, newest first, with unread count; live new ones via SSE `notification.created`.

#### Scenario: Mark read
- **WHEN** user marks all read
- **THEN** unread count 0

#### Scenario: Other business
- **WHEN** user requests notifications of business B, not a member
- **THEN** `404`

#### Scenario: Other user
- **WHEN** U requests notifications
- **THEN** only rows with `user_id = U`
