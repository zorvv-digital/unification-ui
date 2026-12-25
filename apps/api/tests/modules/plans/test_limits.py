"""Scenarios: platform/plans."""

import asyncio
from collections.abc import Callable
from uuid import UUID

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_sessionmaker
from app.core.errors import ApiError
from app.modules.identity.models import Workspace
from app.modules.plans.models import Plan
from app.modules.plans.service import (
    get_limit,
    get_usage,
    record_usage,
    register_counter,
    require_limit,
    set_limits,
)
from tests.people import Person, add_member

People = Callable[..., Person]


@pytest.fixture
async def a(people: People) -> UUID:
    return UUID(await people("Omar").new_workspace("A"))


@pytest.fixture
async def b(people: People) -> UUID:
    return UUID(await people("Bilal").new_workspace("B"))


@pytest.fixture
def twenty_tags(monkeypatch: pytest.MonkeyPatch) -> None:
    async def count(session: AsyncSession, workspace_id: UUID) -> int:
        return 20

    monkeypatch.setattr("app.modules.plans.service._counters", {"tags": count})


async def test_new_business(session: AsyncSession, a: UUID) -> None:
    assert await get_limit(session, a, "members") == 20
    plan = await session.scalar(select(Plan).join(Workspace).where(Workspace.id == a))
    assert plan.key == "standard"
    assert plan.limits == {
        "members": 20,
        "products": 5000,
        "files": 200,
        "instructions": 50,
        "tags": 50,
        "contact_fields": 10,
    }


async def test_heavy_ai_use(session: AsyncSession, a: UUID) -> None:
    """No limit exists for AI use: recording any amount works."""
    for number in range(3):
        await record_usage(session, a, "ai_reply", "model", 10**8, 10**8, None, f"job-{number}")
    plan = await session.scalar(select(Plan))
    assert not [key for key in plan.limits if "ai" in key]


async def test_at_the_limit(session: AsyncSession, a: UUID, twenty_tags: None) -> None:
    await set_limits(session, a, {"tags": 20}, set_by=None)

    with pytest.raises(ApiError) as error:
        await require_limit(session, a, "tags")

    assert error.value.status == 403
    assert error.value.body["error"] == "limit_reached"
    assert (error.value.body["limit"], error.value.body["used"]) == (20, 20)


async def test_member_21(people: People, session: AsyncSession) -> None:
    omar = people("Omar")
    a = await omar.new_workspace("A")
    for number in range(19):
        await add_member(a, people(f"M{number}"))

    response = await omar.post(f"/workspaces/{a}/invites", {"email": "m21@example.com"})

    assert (response.status_code, response.json()["error"]) == (403, "limit_reached")
    assert response.json()["message"] == (
        "You've reached 20 team members. Remove a member, or contact us to add more."
    )


async def test_message_has_the_business_own_number(
    session: AsyncSession, a: UUID, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def count(session: AsyncSession, workspace_id: UUID) -> int:
        return 5000

    monkeypatch.setattr("app.modules.plans.service._counters", {"products": count})

    with pytest.raises(ApiError, match="You've reached 5,000 products. Delete some, or contact"):
        await require_limit(session, a, "products")


async def test_room_for_several(session: AsyncSession, a: UUID, twenty_tags: None) -> None:
    await require_limit(session, a, "tags", adding=30)
    with pytest.raises(ApiError):
        await require_limit(session, a, "tags", adding=31)


async def test_raised(session: AsyncSession, a: UUID, b: UUID) -> None:
    await set_limits(session, a, {"members": 40}, set_by=None)

    assert await get_limit(session, a, "members") == 40
    assert await get_limit(session, b, "members") == 20


async def test_lowered_below_use_removes_nothing(
    session: AsyncSession, a: UUID, twenty_tags: None
) -> None:
    await set_limits(session, a, {"tags": 5}, set_by=None)

    assert await get_usage(session, a, "tags") == (20, 5)
    with pytest.raises(ApiError):
        await require_limit(session, a, "tags")


async def test_unknown_key(session: AsyncSession, a: UUID) -> None:
    with pytest.raises(KeyError):
        await require_limit(session, a, "tigers")


async def test_two_at_once(a: UUID, monkeypatch: pytest.MonkeyPatch) -> None:
    """One place is left; both ask, then both add."""
    async with get_sessionmaker()() as session:
        await session.execute(text("CREATE TABLE IF NOT EXISTS test_things (workspace_id uuid)"))
        await set_limits(session, a, {"tags": 1}, set_by=None)
        await session.commit()

    async def count(session: AsyncSession, workspace_id: UUID) -> int:
        return await session.scalar(text("SELECT count(*) FROM test_things"))

    monkeypatch.setattr("app.modules.plans.service._counters", {"tags": count})

    async def add() -> bool:
        async with get_sessionmaker()() as session:
            try:
                await require_limit(session, a, "tags")
            except ApiError:
                return False
            await asyncio.sleep(0.05)
            await session.execute(text("INSERT INTO test_things VALUES (:id)"), {"id": a})
            await session.commit()
            return True

    try:
        assert sorted(await asyncio.gather(add(), add())) == [False, True]
    finally:
        async with get_sessionmaker()() as session:
            await session.execute(text("DROP TABLE test_things"))
            await session.commit()


def test_a_counter_is_registered_once() -> None:
    async def count(session: AsyncSession, workspace_id: UUID) -> int:
        return 0

    with pytest.raises(ValueError):
        register_counter("members", count)
