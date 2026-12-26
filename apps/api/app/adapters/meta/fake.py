import mimetypes
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from app.ports.channel import (
    Account,
    Channel,
    InboundEvent,
    MetaError,
    OutboundMessage,
    Recipient,
    SendResult,
)
from app.ports.storage import Storage


@dataclass
class FakeChannel(Channel):
    """Stand-in for Meta: sends nothing. Tests read `sent`; `failures` are raised first."""

    storage: Storage
    sent: list[tuple[Account, Recipient, OutboundMessage]] = field(default_factory=list)
    failures: list[Exception] = field(default_factory=list)

    async def send(
        self, account: Account, recipient: Recipient, message: OutboundMessage
    ) -> SendResult:
        if self.failures:
            raise self.failures.pop(0)
        if message.text == "fail":
            raise MetaError("Test: the platform refused it")
        self.sent.append((account, recipient, message))
        return SendResult(f"test.{uuid4()}")

    async def mark_read(self, account: Account, external_message_id: str) -> None: ...

    async def get_media(self, account: Account, ref: str) -> tuple[bytes, str]:
        """The development command puts the file in our own storage; `ref` is its key."""
        mime = mimetypes.guess_type(ref)[0] or "application/octet-stream"
        return await self.storage.read(ref), mime

    async def get_profile(self, account: Account, external_id: str) -> Recipient | None:
        return None

    def read_event(self, payload: dict[str, Any]) -> InboundEvent:
        return InboundEvent.model_validate(payload)
