from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

ChannelType = Literal["whatsapp", "instagram", "messenger"]
MessageStatus = Literal["sent", "delivered", "read", "failed"]


@dataclass(frozen=True)
class Account:
    """A connected number, Instagram account or Page of a business."""

    type: ChannelType
    external_id: str
    token: str | None = field(default=None, repr=False)
    waba_id: str | None = None
    """WhatsApp: the WhatsApp Business Account that the number belongs to."""


class Recipient(BaseModel):
    """The customer, as the platform tells it. Which ids are filled in depends on the channel."""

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
    status: MessageStatus = "sent"
    """Only for messages of the business: how far it got."""
    sent_at: datetime
    is_history: bool = False
    """An old message, imported after connecting: no AI, no alert, not unread, nobody waits."""
    media_follows: bool = False
    """History: the file comes later, in a second message with the same id."""


class StatusUpdate(BaseModel):
    account_type: ChannelType
    account_external_id: str
    external_id: str | None = None
    customer_external_id: str | None = None
    up_to: datetime | None = None
    """Messenger names no message: everything sent to this customer up to this time."""
    status: MessageStatus
    error_code: str | None = None


class MessageDeleted(BaseModel):
    """The customer deleted a message."""

    account_type: ChannelType
    account_external_id: str
    external_id: str


class HistoryProgress(BaseModel):
    account_external_id: str
    status: Literal["running", "done", "not_shared", "failed"]


class PhonebookEntry(BaseModel):
    """A contact saved in the WhatsApp Business phone app."""

    account_external_id: str
    customer: Recipient


class AccountChange(BaseModel):
    """What Meta says about a whole WhatsApp Business Account, or one number of it."""

    waba_id: str
    phone: str | None = None
    """Only digits."""
    event: Literal["lost", "back", "limit"]
    reason: str | None = None
    messaging_limit_tier: str | None = None


class InboundEvent(BaseModel):
    """What one stored webhook holds."""

    messages: list[InboundMessage] = []
    statuses: list[StatusUpdate] = []
    deleted: list[MessageDeleted] = []
    history: list[HistoryProgress] = []
    phonebook: list[PhonebookEntry] = []
    accounts: list[AccountChange] = []
    unhandled: bool = False
    """It holds something that we don't use."""


@dataclass(frozen=True)
class OutboundFile:
    data: bytes
    mime: str
    filename: str | None
    url: str
    """A link that works for some minutes: Instagram and Messenger fetch the file themselves."""


@dataclass(frozen=True)
class Template:
    """WhatsApp: a text that Meta approved, with values for its variables {{1}}, {{2}}…"""

    name: str
    language: str
    variables: tuple[str, ...] = ()


@dataclass(frozen=True)
class OutboundMessage:
    type: Literal["text", "image", "document", "template"]
    text: str | None = None
    file: OutboundFile | None = None
    template: Template | None = None
    reply_to_external_id: str | None = None
    human_agent: bool = False
    """Instagram, Messenger after 24 hours: Meta's tag that says a person wrote it."""


@dataclass(frozen=True)
class SendResult:
    external_message_id: str
    other_ids: tuple[str, ...] = ()
    """Instagram, Messenger: a file and its text leave as two messages. The text's id."""


class ChannelError(Exception):
    """The platform didn't take the message. `code` is saved with it."""

    code = "channel_error"


class MetaError(ChannelError):
    """Any other refusal."""


class PermissionMissing(MetaError):
    """Meta didn't give our app this permission, or the person took it away."""

    code = "permission_missing"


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
    """The platform is down, or the account isn't connected. Nothing was sent: try again."""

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
    async def get_profile(self, account: Account, external_id: str) -> Recipient | None:
        """Instagram, Messenger: their messages hold only an id. The person's name and username."""

    @abstractmethod
    def read_event(self, payload: dict[str, Any]) -> InboundEvent:
        """Turns a stored webhook into our own shape."""
