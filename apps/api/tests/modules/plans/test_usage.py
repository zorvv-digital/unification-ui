"""Scenarios: platform/usage."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.plans.models import UsageEvent
from app.modules.plans.service import count_usage, record_usage
from tests.people import Person

NOW = datetime.now(UTC)
START, END = NOW - timedelta(hours=1), NOW + timedelta(hours=1)


@pytest.fixture
async def a(people: Callable[..., Person]) -> UUID:
    return UUID(await people("Omar").new_workspace("A"))


@pytest.fixture
async def b(people: Callable[..., Person]) -> UUID:
    return UUID(await people("Bilal").new_workspace("B"))


async def test_ai_reply(session: AsyncSession, a: UUID) -> None:
    message_id = uuid4()

    await record_usage(session, a, "ai_reply", "some-model", 900, 40, message_id, "job-1")

    [event] = await session.scalars(select(UsageEvent))
    assert (event.workspace_id, event.kind, event.model) == (a, "ai_reply", "some-model")
    assert (event.tokens_in, event.tokens_out, event.ref_id) == (900, 40, message_id)


async def test_job_retried(session: AsyncSession, a: UUID) -> None:
    for _ in range(2):
        await record_usage(session, a, "ai_reply", "some-model", 900, 40, None, "job-1")

    assert await count_usage(session, a, "ai_reply", START, END) == 1


async def test_other_business(session: AsyncSession, a: UUID, b: UUID) -> None:
    await record_usage(session, b, "ai_reply", "some-model", 900, 40, None, "job-1")

    assert await count_usage(session, a, "ai_reply", START, END) == 0


async def test_period_and_kind(session: AsyncSession, a: UUID) -> None:
    await record_usage(session, a, "ai_reply", "some-model", 1, 1, None, "job-1")
    await record_usage(session, a, "playground", "some-model", 1, 1, None, "job-2")

    assert await count_usage(session, a, "ai_reply", START, END) == 1
    assert await count_usage(session, a, "ai_reply", START, NOW - timedelta(minutes=1)) == 0
