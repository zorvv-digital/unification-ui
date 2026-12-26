from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field

from app.core.schemas import Text
from app.modules.ai.handover_reasons import HandoverReason
from app.modules.ai.hours import TimeRange


class OpenHandover(BaseModel):
    """ "This chat is handed over: ready to buy. Wants 2 iPhones today." """

    reason: HandoverReason
    reason_text: str
    """For people: "ready to buy"."""
    message: str
    at: datetime


class ChatAi(BaseModel):
    """What a chat shows about the AI. Settings, list and chat all show this, so they agree."""

    chat_switch: bool
    """Only this chat's own switch."""
    effective: bool
    """The AI is on here: this switch and everything above it."""
    reason: str | None
    reason_text: str | None
    """Why the AI doesn't reply, or didn't. Only for the team."""
    failed: bool
    """The AI couldn't answer: a person must."""
    handover: OpenHandover | None


# Settings -> AI controls


class PlatformSwitches(BaseModel):
    whatsapp: bool
    instagram: bool
    messenger: bool


class AiControls(BaseModel):
    enabled: bool
    """The switch of the whole business."""
    platforms: PlatformSwitches
    delay_min_s: int
    delay_max_s: int
    """The AI waits a random time between these two, in seconds."""
    human_first_s: int
    """The team gets this long to reply first."""
    hours_enabled: bool
    hours: list[TimeRange]
    """In the timezone of the business."""
    away_text: str
    """`{time}` becomes the time when the AI is back."""
    away_says_ai: bool


Seconds = Annotated[int, Field(ge=0, le=3600)]


class AiControlsChange(BaseModel):
    """Only what changes."""

    enabled: bool | None = None
    delay_min_s: Seconds | None = None
    delay_max_s: Seconds | None = None
    human_first_s: Seconds | None = None
    hours_enabled: bool | None = None
    hours: Annotated[list[TimeRange], Field(max_length=50)] | None = None
    """All rows: it replaces the old ones."""
    away_text: Text(300) | None = None
    away_says_ai: bool | None = None


class Switch(BaseModel):
    """The wanted value, not "the other one". Why: two people who click at once do no harm."""

    enabled: bool


class ReplyDraft(BaseModel):
    text: str


class AiFailures(BaseModel):
    count: int
    """Chats that the AI couldn't answer and nobody has answered since."""
