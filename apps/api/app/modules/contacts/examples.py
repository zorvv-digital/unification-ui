from datetime import UTC, date, datetime, timedelta

from app.modules.contacts.schemas import Contact, ContactField
from app.modules.example_ids import (
    CAR,
    CHAT_CLOSED,
    CHAT_OPEN,
    CHAT_PERSON_ONLY,
    CITY,
    KHALID,
    LINA,
    SARA_INSTAGRAM,
    SARA_WHATSAPP,
)

NOW = datetime.now(UTC).replace(microsecond=0)

CONTACTS = [
    Contact(
        id=SARA_WHATSAPP,
        channel="whatsapp",
        name="Sara",
        phone="+971500000001",
        birthday=date(1995, 8, 1),
        agreed_to_offers=True,
        tags=[],
        fields={CITY: "Dubai"},
        last_message_at=NOW - timedelta(minutes=12),
        conversation_id=CHAT_OPEN,
    ),
    Contact(
        id=SARA_INSTAGRAM,
        channel="instagram",
        name="sara.styles",
        phone=None,
        birthday=None,
        agreed_to_offers=False,
        tags=[],
        fields={},
        last_message_at=NOW - timedelta(days=2),
        conversation_id=CHAT_PERSON_ONLY,
    ),
    Contact(
        id=KHALID,
        channel="messenger",
        name="خالد",
        phone=None,
        birthday=None,
        agreed_to_offers=False,
        tags=[],
        fields={CITY: "Sharjah", CAR: "Land Cruiser"},
        last_message_at=NOW - timedelta(days=8),
        conversation_id=CHAT_CLOSED,
    ),
    Contact(
        id=LINA,
        channel="whatsapp",
        name="Lina (never wrote)",
        phone="+971500000002",
        birthday=None,
        agreed_to_offers=True,
        tags=[],
        fields={},
        last_message_at=None,
        conversation_id=None,
    ),
]
FIELDS = [
    ContactField(id=CITY, label="City", position=1, contacts_with_value=214),
    ContactField(id=CAR, label="Car", position=2, contacts_with_value=3),
]
