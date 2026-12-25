import asyncio
import json
from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.modules.identity.access import LoggedIn, get_access
from app.realtime.hub import realtime

router = APIRouter(tags=["live updates"])


async def _stream(workspace_id: UUID) -> AsyncIterator[str]:
    with realtime.subscribe(workspace_id) as queue:
        # Sent at once, so the browser knows that the stream is open.
        yield ": connected\n\n"
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), get_settings().sse_heartbeat_seconds)
            except TimeoutError:
                # Keeps proxies from closing a quiet stream.
                yield ": heartbeat\n\n"
            else:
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
        _stream(wid),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
