from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, StringConstraints

from app.core.schemas import Channel, Text
from app.modules.tagging.schemas import TagColor


class Tag(BaseModel):
    id: UUID
    name: str
    color: TagColor
    ai: bool
    """The AI added it: show ✨."""


class Contact(BaseModel):
    id: UUID
    channel: Channel
    name: str
    phone: str | None
    """Hidden digits when the person may not see phone numbers; `null` on Instagram, Messenger."""
    birthday: date | None
    agreed_to_offers: bool
    tags: list[Tag]
    fields: dict[UUID, str]
    """`contact field id: value`"""
    last_message_at: datetime | None
    conversation_id: UUID | None
    """`null` = never wrote: no "Open chat"."""


class NewContact(BaseModel):
    name: Text(200)
    phone: str
    agreed_to_offers: bool = False


class ContactChange(BaseModel):
    name: Text(200) | None = None
    birthday: date | None = None
    fields: dict[UUID, Annotated[str, StringConstraints(max_length=500)] | None] | None = None
    """Only the changed ones; `null` empties a field."""
    agreed_to_offers: bool | None = None


class ContactField(BaseModel):
    id: UUID
    label: str
    position: int
    contacts_with_value: int


class ContactFields(BaseModel):
    items: list[ContactField]
    used: int
    limit: int


class NewContactField(BaseModel):
    label: Text(40)


class ContactFieldChange(BaseModel):
    label: Text(40) | None = None
    position: int | None = None
