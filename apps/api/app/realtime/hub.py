"""Live updates in memory: one backend process, so no shared channel is needed (design D12)."""

import asyncio
from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from app.ports.realtime import Event, Realtime


class InMemoryRealtime(Realtime):
    def __init__(self) -> None:
        self._streams: defaultdict[UUID, set[asyncio.Queue[Event]]] = defaultdict(set)

    def publish(self, workspace_id: UUID, type: str, data: dict[str, str]) -> None:
        for queue in self._streams.get(workspace_id, ()):
            queue.put_nowait(Event(type, data))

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
publish = realtime.publish
