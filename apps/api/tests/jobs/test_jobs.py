import asyncio
import time
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from procrastinate import periodic
from sqlalchemy import text

from app.core.db import get_sessionmaker
from app.jobs.app import GiveUp, enqueue, job, jobs_app, requeue_stalled_jobs
from tests.conftest import running_workers
from tests.helpers import eventually

calls: list[str] = []
cut_off: list[str] = []


@pytest.fixture(autouse=True)
def reset() -> None:
    calls.clear()
    cut_off.clear()


@job("test.record", queue="fast")
async def record(text: str) -> None:
    calls.append(text)


@job("test.fails", queue="fast")
async def fails(times: int) -> None:
    calls.append("run")
    if len(calls) <= times:
        raise ValueError(f"failure {len(calls)}")


@job("test.gives_up", queue="fast", on_failed=lambda **_: _message_failed("gave up"))
async def gives_up() -> None:
    calls.append("run")
    raise GiveUp("Window closed")


@job("test.slow", queue="slow")
async def slow() -> None:
    calls.append("slow started")
    await asyncio.sleep(60)


async def _message_failed(message_id: str) -> None:
    cut_off.append(message_id)


@job("test.send", queue="fast", on_failed=_message_failed, repeat_if_cut_off=False)
async def send(message_id: str) -> None:
    calls.append(message_id)
    await asyncio.sleep(60)


@job("test.daily", queue="slow", cron="0 9 * * *", timezone="Asia/Dubai")
async def daily() -> None:
    pass


async def add(name: str, *, run_at: datetime | None = None, **args: object) -> int:
    async with get_sessionmaker()() as session:
        job_id = await enqueue(session, name, run_at=run_at, **args)
        await session.commit()
    return job_id


async def row(job_id: int) -> tuple[str, int]:
    async with get_sessionmaker()() as session:
        query = text("SELECT status::text, attempts FROM procrastinate_jobs WHERE id = :id")
        return tuple((await session.execute(query, {"id": job_id})).one())


async def execute(sql: str, **params: object) -> None:
    async with get_sessionmaker()() as session:
        await session.execute(text(sql), params)
        await session.commit()


async def test_example_echo_is_enqueued_and_run(workers: None) -> None:
    job_id = await add("example.echo", text="hi")

    async def done() -> bool:
        return await row(job_id) == ("succeeded", 1)

    await eventually(done)


async def test_job_is_enqueued_and_run(workers: None) -> None:
    await add("test.record", text="hi")

    await eventually(lambda: calls == ["hi"])
    await asyncio.sleep(0.2)
    assert calls == ["hi"]  # once


async def test_job_of_a_rolled_back_change_is_not_stored(workers: None) -> None:
    async with get_sessionmaker()() as session:
        await enqueue(session, "test.record", text="hi")
        await session.rollback()

    await asyncio.sleep(0.3)
    assert calls == []


async def test_job_succeeds_on_retry(workers: None) -> None:
    job_id = await add("test.fails", times=1)

    async def done() -> bool:
        return await row(job_id) == ("succeeded", 2)

    await eventually(done, timeout=15)
    assert len(calls) == 2


async def test_job_fails_permanently(workers: None) -> None:
    job_id = await add("test.fails", times=99)

    async def done() -> bool:
        return await row(job_id) == ("failed", 3)

    await eventually(done, timeout=20)
    async with get_sessionmaker()() as session:
        error = await session.scalar(text("SELECT error FROM job_errors"))
    assert error == "ValueError: failure 3"
    await asyncio.sleep(0.3)
    assert len(calls) == 3


async def test_job_that_gives_up_is_not_tried_again(workers: None) -> None:
    job_id = await add("test.gives_up")

    async def done() -> bool:
        return await row(job_id) == ("failed", 1)

    await eventually(done)
    assert calls == ["run"]
    assert cut_off == ["gave up"]


async def test_scheduled_job_waits(workers: None) -> None:
    job_id = await add(
        "test.record", text="later", run_at=datetime.now(UTC) + timedelta(minutes=10)
    )
    await asyncio.sleep(0.5)
    assert calls == []

    # Its time comes.
    await execute("UPDATE procrastinate_jobs SET scheduled_at = now() WHERE id = :id", id=job_id)

    await eventually(lambda: calls == ["later"], timeout=60)


async def test_backend_restarts() -> None:
    for number in range(5):
        await add("test.record", text=str(number))

    async with running_workers():
        await eventually(lambda: sorted(calls) == ["0", "1", "2", "3", "4"])


async def test_slow_work_doesnt_hold_up_fast_work(workers: None) -> None:
    for _ in range(5):
        await add("test.slow")
    await eventually(lambda: "slow started" in calls)

    await add("test.record", text="AI reply")

    await eventually(lambda: "AI reply" in calls, timeout=2)


async def crash(job_id: int) -> None:
    """What a crash leaves behind: the job is still `doing`, its worker is gone."""
    await execute(
        "UPDATE procrastinate_jobs SET status = 'doing', worker_id = NULL WHERE id = :id",
        id=job_id,
    )


async def test_job_cut_off() -> None:
    job_id = await add("test.record", text="import")
    await crash(job_id)

    async with running_workers():
        await eventually(lambda: calls == ["import"])


async def test_send_cut_off() -> None:
    job_id = await add("test.send", message_id="m1")
    await crash(job_id)

    async with running_workers():
        await eventually(lambda: cut_off == ["m1"])
        await asyncio.sleep(0.3)

    assert calls == []
    assert (await row(job_id))[0] == "failed"


async def test_send_cut_off_by_a_shutdown() -> None:
    job_id = await add("test.send", message_id="m1")

    async with running_workers():
        await eventually(lambda: calls == ["m1"])

    assert cut_off == ["m1"]
    assert (await row(job_id))[0] not in ("todo", "doing")


async def test_long_job_stopped_by_a_shutdown_runs_again() -> None:
    job_id = await add("test.slow")

    async with running_workers():
        await eventually(lambda: calls == ["slow started"])

    assert (await row(job_id))[0] == "todo"


async def test_running_job_is_not_taken_for_a_cut_off_one(workers: None) -> None:
    job_id = await add("test.slow")
    await eventually(lambda: calls == ["slow started"])

    await requeue_stalled_jobs()

    assert (await row(job_id))[0] == "doing"


def dubai(hour: int, minute: int = 0) -> float:
    return datetime(2026, 12, 25, hour, minute, tzinfo=ZoneInfo("Asia/Dubai")).timestamp()


def due(at: float) -> list[int]:
    """The times that a freshly started backend adds the daily job for."""
    deferrer = periodic.PeriodicDeferrer(jobs_app.periodic_registry, **jobs_app.periodic_defaults)
    return [
        time for task, time in deferrer.get_previous_tasks(at) if task.task.name == "test.daily"
    ]


async def daily_jobs() -> int:
    async with get_sessionmaker()() as session:
        return await session.scalar(
            text("SELECT count(*) FROM procrastinate_jobs WHERE task_name = 'test.daily'")
        )


async def test_daily_job() -> None:
    assert due(dubai(9, 1)) == [dubai(9)]

    async with jobs_app.open_async():
        for _ in range(2):  # a restart on the same day
            deferrer = periodic.PeriodicDeferrer(
                jobs_app.periodic_registry, **jobs_app.periodic_defaults
            )
            await deferrer.defer_jobs(deferrer.get_previous_tasks(dubai(9, 1)))

    assert await daily_jobs() == 1


async def test_daily_job_missed() -> None:
    # Down at 09:00, started again at 12:00.
    assert due(dubai(12)) == [dubai(9)]


async def test_api_keeps_running_without_its_database(monkeypatch: pytest.MonkeyPatch) -> None:
    async def refuse(*_: object, **__: object) -> None:
        raise ConnectionError("no database")

    monkeypatch.setattr(jobs_app.connector, "open_async", refuse)
    started = time.monotonic()

    async with running_workers() as workers:
        await asyncio.sleep(0.2)
        assert not workers.done()

    assert time.monotonic() - started < 2
