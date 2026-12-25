"""Meta's time limits. Breaking them gets the account of the business limited."""

from datetime import datetime, timedelta
from typing import Literal

ReplyState = Literal["open", "person_only", "closed", "template_only"]
FREE = timedelta(hours=24)
HUMAN_AGENT = timedelta(days=7)


def reply_state(
    channel: str, last_inbound_at: datetime | None, now: datetime
) -> tuple[ReplyState, datetime | None]:
    """The state, and when it ends (`None` = only when the customer writes)."""
    if last_inbound_at and now <= last_inbound_at + FREE:
        return "open", last_inbound_at + FREE
    if channel == "whatsapp":
        return "template_only", None
    if last_inbound_at and now <= last_inbound_at + HUMAN_AGENT:
        return "person_only", last_inbound_at + HUMAN_AGENT
    return "closed", None


def may_send(state: ReplyState, sender_type: str) -> bool:
    """After 24 hours only a person: Meta says such messages are written by hand."""
    return state == "open" or (state == "person_only" and sender_type == "person")
