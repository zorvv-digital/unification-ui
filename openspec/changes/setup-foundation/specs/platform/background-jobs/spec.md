# Spec Delta

## Purpose

Lets features run slow or delayed work (processing webhooks, AI replies, campaign sends) outside the web request, using only Postgres.

## ADDED Requirements

### Requirement: Run a job in the background
The system SHALL let any feature enqueue a named job with JSON arguments. The backend runs it in the background, inside the same process, and the request that enqueued it does not wait.

#### Scenario: Job is enqueued and run
- **WHEN** a feature enqueues job `example.echo` with `{"text": "hi"}`
- **THEN** the enqueue call returns immediately, and the backend runs the job once with those arguments

### Requirement: Retry failed jobs
A failed job SHALL be retried with increasing delay, up to a per-job maximum (default 3 attempts). After the last attempt, it is kept with status `failed` and its error.

#### Scenario: Job succeeds on retry
- **WHEN** a job fails on its first attempt and succeeds on its second
- **THEN** the job ends with status `succeeded`, and it was attempted exactly 2 times

#### Scenario: Job fails permanently
- **WHEN** a job fails on all 3 attempts
- **THEN** it is stored with status `failed`, the last error message and attempt count 3, and it is not run again automatically

### Requirement: Schedule a job for later
The system SHALL let a feature enqueue a job to run at a specific future time.

#### Scenario: Scheduled job waits
- **WHEN** a job is scheduled for 10 minutes from now
- **THEN** the backend does not run it before that time, and runs it within 1 minute after that time

### Requirement: Recurring jobs
The system SHALL support jobs that run on a fixed schedule (cron-style), for example once a day.

#### Scenario: Daily job
- **WHEN** a job is registered to run every day at 09:00 Asia/Dubai
- **THEN** the backend runs it once per day at that time, and never twice for the same day, even after a restart

### Requirement: Jobs survive restarts
Jobs SHALL be stored in Postgres, so none are lost when the backend restarts.

#### Scenario: Backend restarts
- **WHEN** 5 jobs are waiting when the backend stops, and the backend is then started
- **THEN** all 5 jobs run

### Requirement: Fast and slow work are separate
Messages, AI replies and alerts SHALL run in the `fast` queue; campaigns, imports, tagging and cleanup in the `slow` queue. One SHALL NOT hold up the other.

#### Scenario: Slow work doesn't hold up fast work
- **WHEN** the slow queue is full of campaign jobs and an AI reply is due
- **THEN** the AI reply runs at its due time

### Requirement: Recover after a crash
Jobs cut off by a crash SHALL be found and run again, except sends to customers.

#### Scenario: Job cut off
- **WHEN** the backend crashes during an import job
- **THEN** the job runs again after the restart

#### Scenario: Send cut off
- **WHEN** the backend crashes while sending a customer message
- **THEN** the message is not sent again automatically; it is marked failed and a person can retry

#### Scenario: Daily job missed
- **WHEN** the backend was down at the daily job's time and starts again 3 hours later
- **THEN** the daily job runs once
