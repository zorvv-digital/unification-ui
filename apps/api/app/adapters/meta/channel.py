from typing import Any

from app.adapters.meta import messenger, whatsapp
from app.adapters.meta.client import MetaClient
from app.adapters.meta.normalise import read_event
from app.ports.channel import (
    Account,
    Channel,
    ChannelUnavailable,
    InboundEvent,
    OutboundMessage,
    Recipient,
    SendResult,
)


class MetaChannel(Channel):
    def __init__(self, client: MetaClient, app_ids: set[str]) -> None:
        self.client = client
        self.app_ids = app_ids

    async def send(
        self, account: Account, recipient: Recipient, message: OutboundMessage
    ) -> SendResult:
        if not account.token:
            raise ChannelUnavailable("Not connected")
        platform = whatsapp if account.type == "whatsapp" else messenger
        return await platform.send(self.client, account, recipient, message)

    async def mark_read(self, account: Account, external_message_id: str) -> None:
        """Only WhatsApp marks a single message."""
        if account.type == "whatsapp":
            await whatsapp.mark_read(self.client, account, external_message_id)

    async def get_media(self, account: Account, ref: str) -> tuple[bytes, str]:
        if account.type == "whatsapp":
            return await whatsapp.get_media(self.client, account, ref)
        return await self.client.download(ref)  # an open link: our token must not go there

    async def get_profile(self, account: Account, external_id: str) -> Recipient | None:
        if account.type == "whatsapp":
            return None
        return await messenger.get_profile(self.client, account, external_id)

    def read_event(self, payload: dict[str, Any]) -> InboundEvent:
        return read_event(payload, self.app_ids)
