from datetime import UTC, datetime, timedelta

from app.modules.example_ids import (
    CHAT_CLOSED,
    CHAT_OPEN,
    CHAT_PERSON_ONLY,
    KHALID,
    MARIAM,
    SARA_INSTAGRAM,
    SARA_WHATSAPP,
    example_id,
)
from app.modules.inbox.schemas import Conversation, ConversationContact, Message, QuickReply

NOW = datetime.now(UTC).replace(microsecond=0)
ASSIGNEE = Conversation.Assignee(id=MARIAM, name="Mariam Saleh")

CONVERSATIONS = [
    Conversation(
        id=CHAT_OPEN,
        channel="whatsapp",
        channel_status="connected",
        contact=ConversationContact(id=SARA_WHATSAPP, name="Sara", phone="+971500000001"),
        last_message=Conversation.LastMessage(
            text="Is the blue one available?", direction="in", at=NOW - timedelta(minutes=12)
        ),
        unread=2,
        waiting_since=NOW - timedelta(minutes=12),
        assigned_to=None,
        converted=False,
        tags=[],
        reply=Conversation.Reply(state="open", until=NOW + timedelta(hours=23, minutes=48)),
    ),
    Conversation(
        id=CHAT_PERSON_ONLY,
        channel="instagram",
        channel_status="connected",
        contact=ConversationContact(id=SARA_INSTAGRAM, name="sara.styles", phone=None),
        last_message=Conversation.LastMessage(
            text="Thank you!", direction="in", at=NOW - timedelta(days=2)
        ),
        unread=0,
        waiting_since=None,
        assigned_to=ASSIGNEE,
        converted=True,
        tags=[],
        reply=Conversation.Reply(state="person_only", until=NOW + timedelta(days=5)),
    ),
    Conversation(
        id=CHAT_CLOSED,
        channel="messenger",
        channel_status="disconnected",
        contact=ConversationContact(id=KHALID, name="خالد", phone=None),
        last_message=Conversation.LastMessage(
            text="كم السعر؟", direction="in", at=NOW - timedelta(days=8)
        ),
        unread=1,
        waiting_since=NOW - timedelta(days=8),
        assigned_to=None,
        converted=False,
        tags=[],
        reply=Conversation.Reply(state="closed", until=None),
    ),
]

CUSTOMER = Message.Sender(type="customer", id=None, name="Sara")
PERSON = Message.Sender(type="person", id=MARIAM, name="Mariam Saleh")


def _message(number: int, minutes_ago: int, **changes: object) -> Message:
    standard = {
        "id": example_id(7, number),
        "conversation_id": CHAT_OPEN,
        "direction": "in",
        "sender": CUSTOMER,
        "type": "text",
        "text": None,
        "reply_to": None,
        "attachment": None,
        "location": None,
        "status": "received",
        "error": None,
        "client_id": None,
        "sent_at": NOW - timedelta(minutes=minutes_ago),
    }
    return Message.model_validate({**standard, **changes})


PDF = {"name": "Price list.pdf", "mime": "application/pdf", "size_bytes": 210344}

# One of each kind that the chat can show, newest first.
MESSAGES = [
    _message(14, 12, text="Is the blue one available?"),
    _message(13, 13, type="image", attachment={
        "name": None, "mime": "image/jpeg", "size_bytes": 48211, "status": "pending", "url": None,
    }),
    _message(12, 20, direction="out", sender=PERSON, type="document", text="Our prices",
             status="failed", client_id="example-12", attachment={**PDF, "status": "stored",
             "url": "https://example.com/price-list.pdf"},
             error={"code": "channel_error",
                    "message": "Not sent: WhatsApp didn't accept the file."}),
    _message(11, 25, direction="note", sender=PERSON, text="She asked for a discount last month."),
    _message(10, 30, direction="out", sender=PERSON, text="Yes, both are here.", status="read",
             reply_to={"id": example_id(7, 9), "text": "Do you have the iPhone 16 and the Pixel?"}),
    _message(9, 31, text="Do you have the iPhone 16 and the Pixel?"),
    _message(8, 40, type="reaction", text="👍", reply_to={"id": example_id(7, 7), "text": None}),
    _message(7, 41, direction="out", sender=PERSON, text="We're open until 10.",
             status="delivered"),
    _message(6, 50, type="location", location={"latitude": 25.2048, "longitude": 55.2708}),
    _message(5, 51, type="audio", attachment={
        "name": None, "mime": "audio/ogg", "size_bytes": 9120, "status": "failed", "url": None,
    }),
    _message(4, 52, type="unsupported"),
    _message(3, 60, direction="out", status="sent", text="Answered from the phone.",
             sender={"type": "phone_app", "id": None, "name": "Phone"}),
    _message(2, 61, text="مرحبا"),
    _message(1, 62, text="Hi"),
]  # fmt: skip

QUICK_REPLIES = [
    QuickReply(
        id=example_id(8, 1), title="Delivery times", body="We deliver in Dubai within 24 hours."
    ),
    QuickReply(id=example_id(8, 2), title="Location", body="We're in Deira, next to the metro."),
]
