"""Every kind of webhook. The samples follow Meta's documentation, not a real account yet."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.adapters.meta.normalise import read_event
from app.ports.channel import InboundEvent, InboundMessage

FOLDER = Path(__file__).parents[2] / "fixtures/meta"
OUR_APP = "1234567890"


def read(name: str) -> InboundEvent:
    return read_event(json.loads((FOLDER / f"{name}.json").read_text()), {OUR_APP})


def by_id(event: InboundEvent) -> dict[str, InboundMessage]:
    return {message.external_id: message for message in event.messages}


def test_whatsapp_text() -> None:
    [message] = read("whatsapp_text").messages
    assert (message.account_type, message.account_external_id) == ("whatsapp", "1099")
    assert (message.type, message.text) == ("text", "Price of iPhone 16?")
    assert (message.external_id, message.reply_to_external_id) == ("wamid.text", "wamid.0")
    assert message.sent_at == datetime(2025, 12, 21, 10, tzinfo=UTC)
    who = message.customer
    assert (who.wa_id, who.bsuid, who.name) == ("971509876543", "AE.77", "Ahmed")
    assert (who.username, message.from_phone_app) == ("ahmed.k", False)


def test_whatsapp_hides_the_phone() -> None:
    [message] = read("whatsapp_hidden_phone").messages
    assert (message.customer.wa_id, message.customer.bsuid) == (None, "AE.77")
    assert message.customer.name == "Ahmed"


def test_whatsapp_message_types() -> None:
    event = read("whatsapp_kinds")
    found = by_id(event)
    image = found["wamid.image"]
    assert (image.type, image.text, image.media.ref) == ("image", "This one?", "m1")
    assert found["wamid.audio"].media.mime == "audio/ogg; codecs=opus"
    assert found["wamid.document"].media.filename == "Order.pdf"
    assert found["wamid.sticker"].type == "sticker"
    assert found["wamid.video"].type == "video"
    location = found["wamid.location"]
    assert (location.location.latitude, location.text) == (25.2, "Dubai Mall")
    reaction = found["wamid.reaction"]
    assert (reaction.type, reaction.text) == ("reaction", "❤️")
    assert reaction.reply_to_external_id == "wamid.9"
    assert found["wamid.unreact"].text is None
    assert found["wamid.button"].text == "Yes, please"
    assert found["wamid.list"].text == "Blue"
    edit = found["wamid.edit"]
    assert (edit.type, edit.text) == ("text", "Price of iPhone 17?")
    assert edit.reply_to_external_id == "wamid.text"
    assert found["wamid.contacts"].type == found["wamid.unsupported"].type == "unsupported"
    assert "wamid.system" not in found
    assert [deleted.external_id for deleted in event.deleted] == ["wamid.text"]


def test_whatsapp_statuses() -> None:
    statuses = read("whatsapp_statuses").statuses
    assert [(s.external_id, s.status, s.error_code) for s in statuses] == [
        ("wamid.1", "delivered", None),
        ("wamid.2", "failed", "window_closed"),
        ("wamid.3", "read", None),
    ]


def test_whatsapp_phone_app_echo() -> None:
    [message] = read("whatsapp_phone_app_echo").messages
    assert (message.from_phone_app, message.text) == (True, "AED 3,199")
    assert (message.customer.wa_id, message.customer.bsuid) == ("971509876543", "AE.77")


def test_whatsapp_history() -> None:
    event = read("whatsapp_history")
    found = by_id(event)
    assert all(message.is_history for message in event.messages)
    assert {message.customer.wa_id for message in event.messages} == {"971509876543"}
    assert not found["wamid.h1"].from_phone_app
    ours = found["wamid.h2"]
    assert (ours.from_phone_app, ours.status) == (True, "read")
    assert (found["wamid.h3"].type, found["wamid.h3"].media_follows) == ("unsupported", True)
    assert [part.status for part in event.history] == ["running"]
    [file] = read("whatsapp_history_file").messages
    assert (file.external_id, file.media.ref, file.is_history) == ("wamid.h3", "m9", True)
    assert not file.from_phone_app
    assert [part.status for part in read("whatsapp_history_done").history] == ["done"]
    assert [part.status for part in read("whatsapp_history_not_shared").history] == ["not_shared"]


def test_whatsapp_phonebook() -> None:
    [entry] = read("whatsapp_phonebook").phonebook  # the removed one stays with us
    assert (entry.customer.name, entry.customer.wa_id) == ("Pablo Morales", "16505551234")


@pytest.mark.parametrize(
    ("name", "event", "reason"),
    [
        ("whatsapp_phone_app_not_used", "lost", "primary_inactivity"),
        ("whatsapp_banned", "lost", "banned"),
        ("whatsapp_reconnected", "back", None),
        ("whatsapp_limit", "limit", None),
    ],
)
def test_whatsapp_account(name: str, event: str, reason: str | None) -> None:
    [change] = read(name).accounts
    assert (change.waba_id, change.event, change.reason) == ("1023", event, reason)
    if event == "limit":
        assert (change.phone, change.messaging_limit_tier) == ("971501234567", "TIER_10K")


def test_instagram_text() -> None:
    [message] = read("instagram_text").messages
    assert (message.account_type, message.account_external_id) == ("instagram", "178")
    assert (message.external_id, message.reply_to_external_id) == ("ig.1", "ig.0")
    assert message.customer.external_id == "555"
    assert message.sent_at == datetime(2025, 12, 21, 10, tzinfo=UTC)


def test_instagram_message_types() -> None:
    event = read("instagram_kinds")
    found = by_id(event)
    first, second = found["ig.photos"], found["ig.photos#1"]
    assert (first.type, first.text) == ("image", "These two")
    assert (second.text, second.media.ref) == (None, "https://cdn.example.com/2")
    assert found["ig.share"].text == "Blue bag\nhttps://www.instagram.com/p/1"
    assert found["ig.unsupported"].type == "unsupported"
    assert found["ig.press"].text == "Prices"
    reactions = [m for m in event.messages if m.type == "reaction"]
    assert [(m.text, m.reply_to_external_id) for m in reactions] == [("❤️", "ig.0"), (None, "ig.0")]
    assert [deleted.external_id for deleted in event.deleted] == ["ig.deleted"]
    assert [(s.external_id, s.status) for s in event.statuses] == [("ig.0", "read")]


def test_instagram_echo() -> None:
    [message] = read("instagram_echo").messages
    assert (message.from_phone_app, message.customer.external_id) == (True, "555")


def test_messenger_message_types() -> None:
    assert read("messenger_text").messages[0].account_type == "messenger"
    event = read("messenger_kinds")
    found = by_id(event)
    assert found["m.file"].type == "document"
    assert found["m.like"].type == "sticker"
    assert found["m.link"].text == "https://shop.example.com/bag"  # not twice
    assert found["postback.555.1766311200000"].text == "Get started"
    *delivered, read_up_to = event.statuses
    assert [(s.external_id, s.status) for s in delivered] == [
        ("m.8", "delivered"),
        ("m.9", "delivered"),
    ]
    assert (read_up_to.customer_external_id, read_up_to.status) == ("555", "read")
    assert read_up_to.up_to == datetime(2025, 12, 21, 10, tzinfo=UTC)


def test_echo_of_our_own_message_is_left_out() -> None:
    assert [m.external_id for m in read("messenger_echoes").messages] == ["m.page_inbox"]


@pytest.mark.parametrize(
    "payload",
    [
        {"object": "user", "entry": [{"id": "1"}]},
        {"object": "page", "entry": [{"id": "1", "changes": []}]},
        {
            "object": "whatsapp_business_account",
            "entry": [{"id": "1", "changes": [{"field": "new_field", "value": {}}]}],
        },
        {"object": "page", "entry": [{"id": "1", "messaging": [{"sender": {"id": "5"}}]}]},
    ],
)
def test_what_we_dont_use(payload: dict) -> None:
    event = read_event(payload, set())
    assert event.unhandled
    assert event.messages == []
