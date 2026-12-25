import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

import httpx

from app.core.auth import CurrentUser, get_current_user
from app.core.db import get_sessionmaker
from app.jobs.app import enqueue, job
from app.main import app
from app.realtime.hub import publish

A, B = uuid4(), uuid4()


@job("test.publish", queue="fast")
async def publish_job(workspace_id: str) -> None:
    publish(UUID(workspace_id), "message.created", {"message_id": "m1"})


@asynccontextmanager
async def open_stream(server: str, workspace_id: UUID) -> AsyncIterator[AsyncIterator[str]]:
    """The lines of a member's open stream, past the first comment."""
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(
        uuid4(), frozenset({workspace_id})
    )
    async with (
        httpx.AsyncClient(base_url=server, timeout=5) as client,
        client.stream("GET", f"/api/v1/workspaces/{workspace_id}/events") as response,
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


async def test_event_is_delivered(server: str) -> None:
    async with open_stream(server, A) as lines:
        publish(A, "conversation.updated", {"conversation_id": "c1"})

        assert await next_event(lines) == (
            "event: conversation.updated",
            'data: {"conversation_id": "c1"}',
        )


async def test_other_business_doesnt_receive_it(server: str) -> None:
    async with open_stream(server, B) as lines:
        publish(A, "conversation.updated", {"conversation_id": "a"})
        publish(B, "conversation.updated", {"conversation_id": "b"})

        # B's own event is the first one that arrives.
        assert (await next_event(lines))[1] == 'data: {"conversation_id": "b"}'


async def test_not_logged_in(client: httpx.AsyncClient) -> None:
    response = await client.get(f"/api/v1/workspaces/{A}/events")

    assert response.status_code == 401
    assert response.json() == {"error": "not_authenticated", "message": "Please log in."}


async def test_not_a_member(client: httpx.AsyncClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(uuid4(), frozenset({B}))

    assert (await client.get(f"/api/v1/workspaces/{A}/events")).status_code == 404


async def test_job_publishes(server: str, workers: None) -> None:
    async with open_stream(server, A) as lines:
        async with get_sessionmaker()() as session:
            await enqueue(session, "test.publish", workspace_id=str(A))
            await session.commit()

        assert (await next_event(lines))[0] == "event: message.created"


async def test_quiet_stream_sends_a_heartbeat(server: str) -> None:
    async with open_stream(server, A) as lines, asyncio.timeout(2):
        assert await anext(lines) == ""
        assert await anext(lines) == ": heartbeat"
