from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

ChannelType = Literal["whatsapp", "instagram", "messenger"]


@dataclass(frozen=True)
class Account:
    """A connected number, Instagram account or Page of a business."""

    type: ChannelType
    external_id: str
    token: str | None = None


class Recipient(BaseModel):
    """The customer. What the platform tells about a person. Which ids are filled in depends on the channel."""

    external_id: str | None = None
    """Instagram, Messenger: the person's id for this one account."""
    bsuid: str | None = None
    """WhatsApp: the id that always comes; the phone may be missing."""
    wa_id: str | None = None
    phone: str | None = None
    username: str | None = None
    name: str | None = None


class Media(BaseModel):
    ref: str
    """What `get_media` needs."""
    mime: str
    filename: str | None = None


class Location(BaseModel):
    latitude: float
    longitude: float


class InboundMessage(BaseModel):
    """A message from a customer, or one the business sent from its phone app (`from_phone_app`)."""

    account_type: ChannelType
    account_external_id: str
    external_id: str
    customer: Recipient
    type: Literal[
        "text",
        "image",
        "video",
        "audio",
        "document",
        "sticker",
        "location",
        "reaction",
        "unsupported",
    ]
    text: str | None = None
    media: Media | None = None
    location: Location | None = None
    reply_to_external_id: str | None = None
    from_phone_app: bool = False
    sent_at: datetime


class StatusUpdate(BaseModel):
    account_type: ChannelType
    account_external_id: str
    external_id: str
    status: Literal["sent", "delivered", "read", "failed"]
    error_code: str | None = None


class MessageDeleted(BaseModel):
    """The customer deleted a message."""

    account_type: ChannelType
    account_external_id: str
    external_id: str


class InboundEvent(BaseModel):
    """What one stored webhook holds."""

    messages: list[InboundMessage] = []
    statuses: list[StatusUpdate] = []
    deleted: list[MessageDeleted] = []


@dataclass(frozen=True)
class OutboundFile:
    data: bytes
    mime: str
    filename: str | None


@dataclass(frozen=True)
class OutboundMessage:
    type: Literal["text", "image", "document"]
    text: str | None = None
    file: OutboundFile | None = None
    reply_to_external_id: str | None = None
    human_agent: bool = False
    """Instagram, Messenger after 24 hours: Meta's tag that says a person wrote it."""


@dataclass(frozen=True)
class SendResult:
    external_message_id: str


class ChannelError(Exception):
    """The platform didn't take the message. `code` is saved with it."""

    code = "channel_error"


class MetaError(ChannelError):
    """Any other refusal."""


class WindowClosed(ChannelError):
    code = "window_closed"


class TokenInvalid(ChannelError):
    code = "token_invalid"


class RecipientInvalid(ChannelError):
    code = "recipient_invalid"


class RateLimited(ChannelError):
    """Too many at once: try again."""

    code = "rate_limited"


class ChannelUnavailable(ChannelError):
    """The platform is down: try again."""

    code = "channel_unavailable"


class Channel(ABC):
    """WhatsApp, Instagram and Messenger behind one interface."""

    @abstractmethod
    async def send(
        self, account: Account, recipient: Recipient, message: OutboundMessage
    ) -> SendResult:
        """Raises a `ChannelError`."""

    @abstractmethod
    async def mark_read(self, account: Account, external_message_id: str) -> None: ...

    @abstractmethod
    async def get_media(self, account: Account, ref: str) -> tuple[bytes, str]:
        """The file of a customer's message and its type."""

    @abstractmethod
    def read_event(self, payload: dict[str, Any]) -> InboundEvent:
        """Turns a stored webhook into our own shape."""
