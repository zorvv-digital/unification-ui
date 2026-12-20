# Spec Delta

## Purpose

Lets features run slow or delayed work (processing webhooks, AI replies, campaign sends) outside the web request, using only Postgres.

## ADDED Requirements

### Requirement: Run a job in the background
The system SHALL let any feature enqueue a named job with JSON arguments. A separate worker process runs it, and the request that enqueued it does not wait.

#### Scenario: Job is enqueued and run
- **WHEN** a feature enqueues job `example.echo` with `{"text": "hi"}`
- **THEN** the enqueue call returns immediately, and the worker runs the job once with those arguments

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
- **THEN** the worker does not run it before that time, and runs it within 1 minute after that time

### Requirement: Recurring jobs
The system SHALL support jobs that run on a fixed schedule (cron-style), for example once a day.

#### Scenario: Daily job
- **WHEN** a job is registered to run every day at 09:00 Asia/Dubai
- **THEN** the worker runs it once per day at that time, and never twice for the same day, even with more than one worker running

### Requirement: Jobs survive restarts
Jobs SHALL be stored in Postgres, so none are lost when the worker or the API restarts.

#### Scenario: Worker restarts
- **WHEN** 5 jobs are enqueued while the worker is stopped, and the worker is then started
- **THEN** all 5 jobs run
