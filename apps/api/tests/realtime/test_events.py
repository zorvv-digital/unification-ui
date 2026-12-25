import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

import httpx
import pytest

from app.core.db import get_sessionmaker
from app.jobs.app import enqueue, job
from app.realtime.hub import publish
from tests.people import Person, person


@job("test.publish", queue="fast")
async def publish_job(workspace_id: str) -> None:
    publish(UUID(workspace_id), "message.created", {"message_id": "m1"})


@pytest.fixture
def omar(client: httpx.AsyncClient) -> Person:
    return person(client, "Omar")


@pytest.fixture
async def a(omar: Person) -> UUID:
    return UUID(await omar.new_workspace("A"))


@asynccontextmanager
async def open_stream(
    server: str, who: Person, workspace_id: UUID
) -> AsyncIterator[AsyncIterator[str]]:
    """The lines of a member's open stream, past the first comment."""
    path = f"/api/v1/workspaces/{workspace_id}/events"
    async with (
        httpx.AsyncClient(base_url=server, timeout=5) as client,
        client.stream("GET", path, headers=who.headers) as response,
    ):
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        lines = response.aiter_lines()
        assert await anext(lines) == ": connected"
        yield lines


async def next_event(lines: AsyncIterator[str]) -> tuple[str, str]:
    async with asyncio.timeout(2):
        async for line in lines:
            if line.startswith("event: "):
                return line, await anext(lines)
    raise AssertionError("The stream ended")


async def test_event_is_delivered(server: str, omar: Person, a: UUID) -> None:
    async with open_stream(server, omar, a) as lines:
        publish(a, "conversation.updated", {"conversation_id": "c1"})

        assert await next_event(lines) == (
            "event: conversation.updated",
            'data: {"conversation_id": "c1"}',
        )


async def test_other_business_doesnt_receive_it(
    server: str, client: httpx.AsyncClient, omar: Person, a: UUID
) -> None:
    bilal = person(client, "Bilal")
    b = UUID(await bilal.new_workspace("B"))
    async with open_stream(server, bilal, b) as lines:
        publish(a, "conversation.updated", {"conversation_id": "a"})
        publish(b, "conversation.updated", {"conversation_id": "b"})

        # B's own event is the first one that arrives.
        assert (await next_event(lines))[1] == 'data: {"conversation_id": "b"}'


async def test_not_logged_in(client: httpx.AsyncClient) -> None:
    response = await client.get(f"/api/v1/workspaces/{uuid4()}/events")

    assert response.status_code == 401
    assert response.json() == {"error": "not_authenticated", "message": "Please log in."}


async def test_not_a_member(client: httpx.AsyncClient, a: UUID) -> None:
    bilal = person(client, "Bilal")

    assert (await bilal.get(f"/workspaces/{a}/events")).status_code == 404


async def test_job_publishes(server: str, omar: Person, a: UUID, workers: None) -> None:
    async with open_stream(server, omar, a) as lines:
        async with get_sessionmaker()() as session:
            await enqueue(session, "test.publish", workspace_id=str(a))
            await session.commit()

        assert (await next_event(lines))[0] == "event: message.created"


async def test_quiet_stream_sends_a_heartbeat(server: str, omar: Person, a: UUID) -> None:
    async with open_stream(server, omar, a) as lines, asyncio.timeout(2):
        assert await anext(lines) == ""
        assert await anext(lines) == ": heartbeat"
