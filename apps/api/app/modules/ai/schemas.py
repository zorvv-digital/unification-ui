from datetime import datetime

from pydantic import BaseModel

from app.modules.ai.handover_reasons import HandoverReason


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
