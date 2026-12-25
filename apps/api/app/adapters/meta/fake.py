from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from app.ports.channel import (
    Account,
    Channel,
    ChannelError,
    Customer,
    IncomingEvent,
    OutgoingMessage,
)
from app.ports.storage import Storage


@dataclass
class FakeChannel(Channel):
    """Stand-in for Meta: sends nothing. Tests read `sent`; `failures` are raised first."""

    storage: Storage
    sent: list[tuple[Account, Customer, OutgoingMessage]] = field(default_factory=list)
    failures: list[Exception] = field(default_factory=list)

    async def send(self, account: Account, to: Customer, message: OutgoingMessage) -> str:
        if self.failures:
            raise self.failures.pop(0)
        if message.text == "fail":
            raise ChannelError("Test: the platform refused it")
        self.sent.append((account, to, message))
        return f"test.{uuid4()}"

    async def get_media(self, account: Account, ref: str) -> bytes:
        """The development command puts the file in our own storage; `ref` is its key."""
        return await self.storage.read(ref)

    def read_event(self, payload: dict[str, Any]) -> IncomingEvent:
        return IncomingEvent.model_validate(payload)
