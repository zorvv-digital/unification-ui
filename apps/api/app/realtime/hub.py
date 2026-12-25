"""Live updates in memory: one backend process, so no shared channel is needed (design D12)."""

import asyncio
from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from uuid import UUID

from app.ports.realtime import Event, Realtime


class InMemoryRealtime(Realtime):
    def __init__(self) -> None:
        self._streams: defaultdict[UUID, set[asyncio.Queue[Event]]] = defaultdict(set)

    def publish(self, workspace_id: UUID, event: Event) -> None:
        for queue in self._streams.get(workspace_id, ()):
            queue.put_nowait(event)

    @contextmanager
    def subscribe(self, workspace_id: UUID) -> Iterator[asyncio.Queue[Event]]:
        queue: asyncio.Queue[Event] = asyncio.Queue()
        self._streams[workspace_id].add(queue)
        try:
            yield queue
        finally:
            self._streams[workspace_id].discard(queue)
            if not self._streams[workspace_id]:
                del self._streams[workspace_id]


realtime: Realtime = InMemoryRealtime()


def publish(
    workspace_id: UUID, type: str, data: dict[str, str], chat_started_at: datetime | None = None
) -> None:
    realtime.publish(workspace_id, Event(type, data, chat_started_at))
