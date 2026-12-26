from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, StringConstraints

from app.core.schemas import Channel, Text
from app.modules.ai.schemas import ChatAi
from app.modules.contacts.schemas import Tag

MessageType = Literal[
    "text",
    "image",
    "video",
    "audio",
    "document",
    "sticker",
    "location",
    "reaction",
    "template",
    "unsupported",
]
MessageText = Annotated[str, StringConstraints(min_length=1, max_length=4096)]


class ConversationContact(BaseModel):
    id: UUID
    name: str
    phone: str | None


class Conversation(BaseModel):
    class LastMessage(BaseModel):
        text: str
        direction: Literal["in", "out", "note"]
        at: datetime

    class Assignee(BaseModel):
        id: UUID
        """Member id."""
        name: str

    class Reply(BaseModel):
        state: Literal["open", "person_only", "closed", "template_only"]
        """`open` = write normally. `person_only` = Instagram, Messenger, day 2 to 7.
        `closed` = wait for the customer. `template_only` = WhatsApp after 24 hours."""
        until: datetime | None
        """When this state ends; `null` = it only ends when the customer writes."""

    id: UUID
    channel: Channel
    channel_status: Literal["connected", "disconnected"]
    contact: ConversationContact
    last_message: LastMessage | None
    unread: int
    waiting_since: datetime | None
    assigned_to: Assignee | None
    converted: bool
    tags: list[Tag]
    """Empty until tagging is built."""
    reply: Reply
    ai: ChatAi


class Message(BaseModel):
    class Sender(BaseModel):
        type: Literal["customer", "person", "ai", "campaign", "phone_app", "system"]
        id: UUID | None
        """Member id of a person."""
        name: str | None

    class Quote(BaseModel):
        id: UUID
        text: str | None
        """`null` = "Message not available"."""

    class Attachment(BaseModel):
        name: str | None
        mime: str
        size_bytes: int
        status: Literal["pending", "stored", "failed"]
        url: str | None
        """Works for 15 minutes; `null` until the file is stored."""

    class Location(BaseModel):
        latitude: float
        longitude: float

    class Error(BaseModel):
        code: str
        message: str

    id: UUID
    conversation_id: UUID
    direction: Literal["in", "out", "note"]
    sender: Sender
    type: MessageType
    text: str | None
    """For a `reaction`: the emoji; the message it belongs to is in `reply_to`."""
    reply_to: Quote | None
    attachment: Attachment | None
    location: Location | None
    """Only for the type `location`."""
    status: Literal["received", "queued", "sent", "delivered", "read", "failed"]
    error: Error | None
    client_id: str | None
    sent_at: datetime


class NewMessage(BaseModel):
    type: Literal["text", "image", "document"]
    text: MessageText | None = None
    """Needed for a text; the caption of a file."""
    upload_id: UUID | None = None
    """From `POST /uploads`; needed for an image or a document."""
    reply_to_id: UUID | None = None
    client_id: Text(100)
    """Made by the browser. The same one again returns the first message, not a second one."""


class NewNote(BaseModel):
    text: MessageText


class Upload(BaseModel):
    upload_id: UUID
    name: str
    mime: str
    size_bytes: int


class Converted(BaseModel):
    converted: bool


class NewAssignee(BaseModel):
    member_id: UUID


class QuickReply(BaseModel):
    id: UUID
    title: str
    body: str


class QuickReplies(BaseModel):
    items: list[QuickReply]


class NewQuickReply(BaseModel):
    title: Text(60)
    body: Text(1000)


class QuickReplyChange(BaseModel):
    title: Text(60) | None = None
    body: Text(1000) | None = None
