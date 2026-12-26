"""Scenarios: playground/versions."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.models import Agent
from app.modules.ai.prompt_texts import BASE_SECTIONS
from app.modules.playground.models import AgentVersion
from app.modules.playground.versions import add_version, cleanup, lock_agent
from tests.ai import PlannedAi, think, turn_on
from tests.chats import customer
from tests.people import Person, add_member


async def versions(who: Person, wid: str) -> list[dict]:
    """Newest first."""
    answer = await who.get(f"/workspaces/{wid}/playground/versions")
    assert answer.status_code == 200, answer.text
    return answer.json()["items"]


async def act(who: Person, wid: str, version_id: str, what: str, **body: str):
    return await who.post(f"/workspaces/{wid}/playground/versions/{version_id}/{what}", body)


async def change_style(session: AsyncSession, who: Person, wid: str, *styles: str) -> None:
    """As if the builder had changed the agent."""
    for style in styles:
        agent = await lock_agent(session, UUID(wid))
        sections = agent.sections | {"style": style}
        await add_version(session, agent, sections, f"Now {style}", who.id)
        await session.commit()


async def live_style(session: AsyncSession, wid: str) -> str:
    sections = await session.scalar(select(Agent.sections).where(Agent.workspace_id == UUID(wid)))
    return sections["style"]


async def made(session: AsyncSession, wid: str, number: int, *, days_ago: int) -> None:
    await session.execute(
        update(AgentVersion)
        .where(AgentVersion.workspace_id == UUID(wid), AgentVersion.number == number)
        .values(created_at=datetime.now(UTC) - timedelta(days=days_ago))
    )
    await session.commit()


async def test_new_business_has_version_1(omar: Person, a: str, session: AsyncSession) -> None:
    [first] = await versions(omar, a)
    assert first.pop("id") and first.pop("created_at")
    assert first == {
        "number": 1,
        "summary": "The first version",
        "name": None,
        "saved": False,
        "current": True,
        "created_by": {"id": str(omar.id), "name": "Omar"},
    }
    agent = await session.get(Agent, UUID(a))
    assert (agent.name, agent.sections) == ("Noor", BASE_SECTIONS)
    # And it is ready, but off.
    controls = f"/workspaces/{a}/ai-controls"
    assert (await omar.get(controls)).json()["enabled"] is False
    assert (await omar.patch(controls, {"enabled": True})).status_code == 200


async def test_revert(omar: Person, a: str, session: AsyncSession, ai: PlannedAi) -> None:
    """Also for a real customer, at once."""
    await turn_on(a)
    await change_style(session, omar, a, "short", "funny")
    [funny, short, _] = await versions(omar, a)
    assert (funny["number"], funny["current"], short["current"]) == (3, True, False)

    answer = await act(omar, a, short["id"], "revert")
    assert answer.status_code == 200, answer.text
    back = answer.json()
    assert (back["number"], back["summary"], back["current"]) == (4, "Back to version 2", True)
    assert await live_style(session, a) == "short"
    assert [v["number"] for v in await versions(omar, a) if v["current"]] == [4]

    await (await customer(a)).writes("Hi")
    ai.will("Hello")
    await think()
    assert "<style>\nshort\n</style>" in ai.inputs[0].prompt


async def test_save(omar: Person, a: str, session: AsyncSession) -> None:
    await change_style(session, omar, a, "short", "funny")
    [_, short, _] = await versions(omar, a)
    answer = await act(omar, a, short["id"], "save", name=" Before Eid ")
    assert answer.json() == short | {"saved": True, "name": "Before Eid"}
    answer = await act(omar, a, short["id"], "save")  # again: it keeps its name
    assert answer.json() == short | {"saved": True, "name": "Before Eid"}
    await made(session, a, 2, days_ago=400)
    await cleanup()
    assert [v["number"] for v in await versions(omar, a)] == [3, 2, 1]


async def test_old_and_unsaved(omar: Person, a: str, session: AsyncSession) -> None:
    await change_style(session, omar, a, "short", "funny")
    await made(session, a, 1, days_ago=31)
    await made(session, a, 2, days_ago=29)
    await cleanup()
    assert [v["number"] for v in await versions(omar, a)] == [3, 2]


async def test_current(omar: Person, a: str, session: AsyncSession) -> None:
    await made(session, a, 1, days_ago=31)
    await cleanup()
    assert [v["number"] for v in await versions(omar, a)] == [1]
    assert await live_style(session, a) == BASE_SECTIONS["style"]


async def test_other_business(
    omar: Person, a: str, bilal: Person, b: str, session: AsyncSession
) -> None:
    await change_style(session, bilal, b, "theirs")
    [_, first] = await versions(bilal, b)
    for what in ("revert", "save"):
        assert (await act(omar, a, first["id"], what)).status_code == 404
        assert (await act(omar, b, first["id"], what)).status_code == 404
    assert await live_style(session, b) == "theirs"
    assert await live_style(session, a) == BASE_SECTIONS["style"]
    assert [v["saved"] for v in await versions(bilal, b)] == [False, False]


async def test_more_than_a_page(omar: Person, a: str, session: AsyncSession) -> None:
    await change_style(session, omar, a, *map(str, range(50)))
    path = f"/workspaces/{a}/playground/versions"
    first = (await omar.get(path)).json()
    assert [v["number"] for v in first["items"]] == list(range(51, 1, -1))
    rest = (await omar.get(path, cursor=first["next_cursor"])).json()
    assert ([v["number"] for v in rest["items"]], rest["next_cursor"]) == ([1], None)


@pytest.mark.parametrize("permissions", [[], ["agent.edit"]], ids=str)
async def test_who_may(omar: Person, people, a: str, permissions: list[str]) -> None:
    lina = people("Lina")
    await add_member(a, lina, permissions)
    [first] = await versions(omar, a)
    expected = 200 if permissions else 403
    assert (await lina.get(f"/workspaces/{a}/playground/versions")).status_code == expected
    for what in ("save", "revert"):
        assert (await act(lina, a, first["id"], what)).status_code == expected
    newest = (await versions(omar, a))[0]
    assert newest["created_by"]["name"] == ("Lina" if permissions else "Omar")
