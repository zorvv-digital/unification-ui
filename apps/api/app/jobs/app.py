"""Background jobs on Postgres (Procrastinate), run inside this process by `run_workers`."""

import asyncio
import functools
import logging
from collections.abc import Awaitable, Callable
from contextlib import suppress
from datetime import datetime
from typing import Any, Literal

import procrastinate
from procrastinate.jobs import Job, Status
from procrastinate.retry import BaseRetryStrategy, RetryDecision
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.ports.queue import Queue

log = logging.getLogger(__name__)
settings = get_settings()

JobFunction = Callable[..., Awaitable[None]]

jobs_app = procrastinate.App(
    connector=procrastinate.PsycopgConnector(conninfo=settings.database_url, max_size=8),
    # Q3: the default (10 minutes) skips a daily job if the backend was down at its time.
    periodic_defaults={"max_delay": 24 * 60 * 60},
)

# Q4: jobs that are never repeated after they were cut off midway: name -> what to do instead.
_not_repeated: dict[str, JobFunction] = {}


class GiveUp(Exception):
    """Raise it in a job when trying again can't help."""


class _Retry(BaseRetryStrategy):
    """Retry with a longer wait each time, up to `max_attempts` runs."""

    def __init__(self, max_attempts: int, repeatable: bool) -> None:
        self.max_attempts = max_attempts
        self.repeatable = repeatable

    def is_last(self, exception: BaseException, job: Job) -> bool:
        return isinstance(exception, GiveUp) or job.attempts + 1 >= self.max_attempts

    def get_retry_decision(self, *, exception: BaseException, job: Job) -> RetryDecision | None:
        if isinstance(exception, asyncio.CancelledError):  # stopped by a shutdown, not a failure
            return RetryDecision(retry_in={"seconds": 0}) if self.repeatable else None
        if self.is_last(exception, job):
            return None
        runs = job.attempts + 1  # `attempts` counts the earlier runs
        return RetryDecision(
            retry_in={"seconds": settings.job_retry_wait_seconds * 2 ** (runs - 1)}
        )


def job(
    name: str,
    *,
    queue: Literal["fast", "ai", "slow"],
    max_attempts: int = settings.job_max_attempts,
    cron: str | None = None,
    timezone: str | None = None,
    on_failed: JobFunction | None = None,
    repeat_if_cut_off: bool = True,
) -> Callable[[JobFunction], JobFunction]:
    """Register a job. Put blocking or CPU-heavy work in `asyncio.to_thread`.

    `cron`: run it on a schedule, for example "0 9 * * *" with timezone "Asia/Dubai".
    `on_failed`: called with the job's arguments when it failed for good.
    `repeat_if_cut_off`: false for sends to customers. A run cut off by a crash or a shutdown
    then counts as failed for good. Why: the customer could get the message twice.
    """
    retry = _Retry(max_attempts, repeatable=repeat_if_cut_off)

    def register(function: JobFunction) -> JobFunction:
        @functools.wraps(function)
        async def run(context: procrastinate.JobContext, **args: Any) -> None:
            args.pop("timestamp", None)  # added by Procrastinate to scheduled jobs
            try:
                await function(**args)
            except asyncio.CancelledError:
                if on_failed and not repeat_if_cut_off:
                    await on_failed(**args)
                raise
            except Exception as exc:
                await _save_error(context.job, exc)
                if on_failed and retry.is_last(exc, context.job):
                    await on_failed(**args)
                raise

        task = jobs_app.task(
            name=name,
            queue=queue,
            retry=retry,
            pass_context=True,
        )(run)
        if cron:
            jobs_app.periodic(cron=cron, tzinfo=timezone)(task)
        if on_failed and not repeat_if_cut_off:
            _not_repeated[name] = on_failed
        return function

    return register


async def _save_error(job: Job, exc: Exception) -> None:
    async with get_sessionmaker()() as session:
        await session.execute(
            text(
                "INSERT INTO job_errors (job_id, error) VALUES (:id, :error)"
                " ON CONFLICT (job_id) DO UPDATE SET error = :error, created_at = now()"
            ),
            {"id": job.id, "error": f"{type(exc).__name__}: {exc}"},
        )
        await session.commit()


class ProcrastinateQueue(Queue):
    async def enqueue(
        self,
        session: AsyncSession,
        job: str,
        *,
        run_at: datetime | None = None,
        in_line: str | None = None,
        **args: Any,
    ) -> int:
        connection = await session.connection()
        raw = await connection.get_raw_connection()
        return await jobs_app.configure_task(
            job, schedule_at=run_at, lock=in_line, connection=raw.driver_connection
        ).defer_async(**args)


queue: Queue = ProcrastinateQueue()
enqueue = queue.enqueue


async def requeue_stalled_jobs() -> None:
    """Q2: a job cut off by a crash stays `doing`; nothing else restarts it."""
    manager = jobs_app.job_manager
    for stalled in await manager.get_stalled_jobs():
        handler = _not_repeated.get(stalled.task_name)
        if handler:
            log.warning("Job %s (%s) was cut off; not repeated", stalled.id, stalled.task_name)
            await handler(**stalled.task_kwargs)
            await manager.finish_job(stalled, status=Status.FAILED, delete_job=False)
        else:
            log.warning("Job %s (%s) was cut off; running it again", stalled.id, stalled.task_name)
            await manager.retry_job(stalled)


async def _watch_stalled_jobs() -> None:
    while True:
        await requeue_stalled_jobs()
        await asyncio.sleep(settings.job_stalled_check_seconds)


async def _run_worker(queue: str, concurrency: int) -> None:
    await jobs_app.run_worker_async(
        queues=[queue],
        name=queue,
        concurrency=concurrency,
        install_signal_handlers=False,
        fetch_job_polling_interval=settings.job_poll_seconds,
        shutdown_graceful_timeout=settings.job_shutdown_timeout_seconds,
    )
    # It only returns by itself when it lost the database.
    raise ConnectionError(f"Worker '{queue}' stopped")


async def run_workers() -> None:
    """Q1: one worker per kind, so slow work and the AI never hold up messages. Runs until
    cancelled."""
    while True:
        try:
            async with jobs_app.open_async(), asyncio.TaskGroup() as group:
                group.create_task(_run_worker("fast", settings.job_fast_concurrency))
                group.create_task(_run_worker("ai", settings.job_ai_concurrency))
                group.create_task(_run_worker("slow", settings.job_slow_concurrency))
                group.create_task(_watch_stalled_jobs())
        except* Exception as errors:
            # The API must keep running without its database, and recover when it's back.
            log.error("Background jobs stopped, retrying in 5 s: %r", errors.exceptions)
        await asyncio.sleep(5)


async def stop(workers: asyncio.Task[None]) -> None:
    workers.cancel()
    with suppress(asyncio.CancelledError):
        await workers
