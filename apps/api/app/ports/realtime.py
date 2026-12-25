import asyncio
from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from uuid import UUID


@dataclass(frozen=True)
class Event:
    type: str
    data: dict[str, str] = field(default_factory=dict)


class Realtime(ABC):
    """Live updates from the backend to open browsers. Events hold ids only."""

    @abstractmethod
    def publish(self, workspace_id: UUID, type: str, data: dict[str, str]) -> None:
        """Send an event to every open stream of this business. Call it after the commit."""

    @abstractmethod
    def subscribe(self, workspace_id: UUID) -> AbstractContextManager[asyncio.Queue[Event]]:
        """A queue that receives this business's events while the `with` block is open."""
