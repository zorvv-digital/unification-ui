from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, StringConstraints

from app.core.schemas import Channel as ChannelType
from app.core.schemas import Text

# It becomes a part of an address at Meta.
MetaId = Annotated[str, StringConstraints(pattern=r"^[\w-]{1,100}$")]


class ConnectConfig(BaseModel):
    """For Meta's windows. Nothing secret."""

    app_id: str
    graph_version: str
    wa_config_id: str
    fb_login_config_id: str


class Channel(BaseModel):
    class Person(BaseModel):
        id: UUID
        name: str

    id: UUID
    type: ChannelType
    display_name: str
    handle: str | None
    """WhatsApp: the number. Instagram: the username."""
    status: Literal["connected", "needs_reauth", "disconnected"]
    """`needs_reauth` = "Connection lost"."""
    lost_reason: str | None
    """`primary_inactivity` = the phone app wasn't opened."""
    lost_at: datetime | None
    coexistence: bool
    """The number is also used in the WhatsApp Business phone app."""
    history_import_status: Literal["none", "pending", "running", "done", "not_shared", "failed"]
    quality_rating: str | None
    connected_by: Person | None
    connected_at: datetime


class ChannelList(BaseModel):
    items: list[Channel]


class WhatsAppConnect(BaseModel):
    """What Meta's signup window gives the web app."""

    code: Text(2000)
    waba_id: MetaId
    phone_number_id: MetaId | None = None
    """The window may leave it out for a number of the phone app."""
    coexistence: bool


class InstagramStart(BaseModel):
    url: str
    """Open it in the same tab. Instagram brings the person back to Settings > Channels."""


class MessengerCode(BaseModel):
    code: Text(2000)


class MessengerPages(BaseModel):
    class Page(BaseModel):
        id: str
        name: str
        picture_url: str | None
        in_use: bool
        """Connected to another business."""

    session_id: UUID
    """Works for 10 minutes."""
    pages: list[Page]


class MessengerConnect(BaseModel):
    session_id: UUID
    page_id: Text(100)
