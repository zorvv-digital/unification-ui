"""What a chat shows about the AI. Everything else asks here, so nothing is worked out twice."""

from typing import get_args

from app.core.schemas import CHANNEL_NAMES
from app.modules.ai.controls import Controls
from app.modules.ai.handover_reasons import SHOWN
from app.modules.ai.models import Handover
from app.modules.ai.rule import GateReason
from app.modules.ai.schemas import ChatAi, OpenHandover
from app.modules.inbox.models import Conversation

GATE_REASONS = frozenset(get_args(GateReason))

_TEXTS = {
    "business_blocked": "Your account is blocked. Contact us.",
    "channel_disconnected": "{channel} is disconnected. Reconnect in Channels.",
    "agent_not_ready": "The AI agent isn't set up yet. Open the Playground.",
    "account_off": "AI is off for the whole business in Settings.",
    "platform_off": "AI is off for all {channel} chats in Settings.",
    "chat_off": "AI is off in this chat.",
    "human_replied": "AI didn't reply: {name} replied.",
    "person_active": "AI is waiting: {name} was {doing}.",
    "outside_active_hours": "AI is outside its active hours. It replies again at {time}.",
    "window_closed": "AI can't reply: 24 hours passed.",
    "voice_not_supported": "AI can't listen to voice notes yet.",
    "llm_failed": "AI couldn't reply. Please reply to the customer.",
}


def reason_text(reason: str, channel: str, detail: dict | None = None) -> str:
    return _TEXTS[reason].format(channel=CHANNEL_NAMES[channel], **detail or {})


def ai_state(
    controls: Controls, chat: Conversation, *, connected: bool, handover: Handover | None
) -> ChatAi:
    """A closed gate counts now, whatever happened before. With all open: what happened to the
    newest message of the customer."""
    closed = controls.gates(chat.channel, connected=connected, chat_on=chat.ai_enabled).closed()
    detail = None
    if closed:
        reason = closed
    elif chat.ai_failed_at:
        reason = "llm_failed"
    elif chat.ai_reason in GATE_REASONS:
        reason = None  # it is open again; the AI starts with the next message
    else:
        reason, detail = chat.ai_reason, chat.ai_reason_detail
    return ChatAi(
        chat_switch=chat.ai_enabled,
        effective=closed is None,
        reason=reason,
        reason_text=reason_text(reason, chat.channel, detail) if reason else None,
        failed=chat.ai_failed_at is not None,
        handover=OpenHandover(
            reason=handover.reason,
            reason_text=SHOWN.get(handover.reason, handover.reason),
            message=handover.message,
            at=handover.created_at,
        )
        if handover
        else None,
    )
