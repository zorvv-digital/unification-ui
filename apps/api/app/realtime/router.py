import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import suppress
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.core.errors import ApiError
from app.modules.identity.access import Access, LoggedIn, find_access, get_access
from app.modules.identity.models import User
from app.realtime.hub import realtime

router = APIRouter(tags=["live updates"])


async def _access(workspace_id: UUID, user: User) -> Access | None:
    """Asked again for each event. Why: a person who was removed must not hear one more."""
    async with get_sessionmaker()() as session:
        with suppress(ApiError):
            return await find_access(session, workspace_id, user)
    return None


async def _stream(workspace_id: UUID, user: User) -> AsyncIterator[str]:
    with realtime.subscribe(workspace_id) as queue:
        # Sent at once, so the browser knows that the stream is open.
        yield ": connected\n\n"
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), get_settings().sse_heartbeat_seconds)
            except TimeoutError:
                event = None
            access = await _access(workspace_id, user)
            if access is None:
                return  # the browser reconnects and gets the reason
            if event is None:
                # Keeps proxies from closing a quiet stream.
                yield ": heartbeat\n\n"
            elif access.may_see_chat_of(event.chat_started_at):
                yield f"event: {event.type}\ndata: {json.dumps(event.data)}\n\n"


@router.get(
    "/api/v1/workspaces/{wid}/events",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}}},
)
async def events(wid: UUID, caller: LoggedIn) -> StreamingResponse:
    async with get_sessionmaker()() as session:
        await get_access(session, wid, caller.user)
    return StreamingResponse(
        _stream(wid, caller.user),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
