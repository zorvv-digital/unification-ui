"""Scenarios of channels/sending. Shapes: Meta's documentation."""

import httpx
import pytest

from app.adapters.meta.channel import MetaChannel
from app.ports.channel import (
    Account,
    ChannelUnavailable,
    OutboundFile,
    OutboundMessage,
    Recipient,
    RecipientInvalid,
    Template,
    WindowClosed,
)
from tests.meta import PretendMeta, refusal

WHATSAPP = Account("whatsapp", "1099", "token", "1023")
INSTAGRAM = Account("instagram", "178", "token")
MESSENGER = Account("messenger", "1122", "token")
AHMED = Recipient(wa_id="971509876543", bsuid="AE.77", phone="+971509876543")
SARA = Recipient(external_id="555")
WA_SEND, IG_SEND, FB_SEND = (f"POST /v27.0/{id}/messages" for id in ("1099", "178", "1122"))
PHOTO = OutboundFile(b"photo", "image/jpeg", "blue.jpg", "https://files.example.com/blue.jpg")
PDF = OutboundFile(b"pdf", "application/pdf", "Prices.pdf", "https://files.example.com/p.pdf")


def channel(meta: PretendMeta) -> MetaChannel:
    return MetaChannel(meta.client, {"app"})


def text(body: str = "Hello", **more) -> OutboundMessage:
    return OutboundMessage("text", body, **more)


async def test_whatsapp_text() -> None:
    meta = PretendMeta({WA_SEND: {"messages": [{"id": "wamid.1"}]}})
    result = await channel(meta).send(WHATSAPP, AHMED, text(reply_to_external_id="wamid.0"))
    assert result.external_message_id == "wamid.1"
    assert meta.body() == {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": "971509876543",
        "recipient": "AE.77",
        "type": "text",
        "text": {"body": "Hello", "preview_url": True},
        "context": {"message_id": "wamid.0"},
    }


async def test_whatsapp_without_a_phone_number() -> None:
    meta = PretendMeta({WA_SEND: {"messages": [{"id": "wamid.1"}]}})
    await channel(meta).send(WHATSAPP, Recipient(bsuid="AE.77"), text())
    assert "to" not in meta.body()
    assert meta.body()["recipient"] == "AE.77"
    with pytest.raises(RecipientInvalid):
        await channel(meta).send(WHATSAPP, Recipient(), text())


async def test_whatsapp_file() -> None:
    meta = PretendMeta(
        {"POST /v27.0/1099/media": {"id": "m1"}, WA_SEND: {"messages": [{"id": "wamid.1"}]}}
    )
    await channel(meta).send(WHATSAPP, AHMED, OutboundMessage("document", "Our prices", PDF))
    assert b"pdf" in meta.calls[0].content
    assert meta.body()["document"] == {
        "id": "m1",
        "caption": "Our prices",
        "filename": "Prices.pdf",
    }


async def test_template() -> None:
    meta = PretendMeta({WA_SEND: {"messages": [{"id": "wamid.1"}]}})
    template = Template("offer", "en", ("Sara", "20%"))
    await channel(meta).send(WHATSAPP, AHMED, OutboundMessage("template", template=template))
    assert meta.body()["type"] == "template"
    assert meta.body()["template"] == {
        "name": "offer",
        "language": {"code": "en"},
        "components": [
            {
                "type": "body",
                "parameters": [{"type": "text", "text": "Sara"}, {"type": "text", "text": "20%"}],
            }
        ],
    }


async def test_instagram_messenger_text() -> None:
    meta = PretendMeta({IG_SEND: {"message_id": "ig.1"}, FB_SEND: {"message_id": "m.1"}})
    assert (await channel(meta).send(INSTAGRAM, SARA, text())).external_message_id == "ig.1"
    assert meta.calls[0].url.host == "graph.instagram.com"
    assert meta.body() == {"recipient": {"id": "555"}, "message": {"text": "Hello"}}
    sent = await channel(meta).send(MESSENGER, SARA, text(reply_to_external_id="m.0"))
    assert sent.external_message_id == "m.1"
    assert meta.calls[1].url.host == "graph.facebook.com"
    assert meta.body() == {
        "recipient": {"id": "555"},
        "messaging_type": "RESPONSE",
        "message": {"text": "Hello"},
        "reply_to": {"mid": "m.0"},
    }


@pytest.mark.parametrize(("account", "send"), [(INSTAGRAM, IG_SEND), (MESSENGER, FB_SEND)])
async def test_a_person_after_24_hours(account: Account, send: str) -> None:
    meta = PretendMeta({send: {"message_id": "1"}})
    await channel(meta).send(account, SARA, text(human_agent=True))
    assert meta.body()["messaging_type"] == "MESSAGE_TAG"
    assert meta.body()["tag"] == "HUMAN_AGENT"


async def test_a_file_and_its_text_are_two_messages() -> None:
    meta = PretendMeta({FB_SEND: [{"message_id": "m.1"}, {"message_id": "m.2"}]})
    result = await channel(meta).send(MESSENGER, SARA, OutboundMessage("image", "Blue", PHOTO))
    assert (result.external_message_id, result.other_ids) == ("m.1", ("m.2",))
    assert meta.body(0)["message"] == {
        "attachment": {"type": "image", "payload": {"url": PHOTO.url}}
    }
    assert meta.body(1)["message"] == {"text": "Blue"}


async def test_only_the_file_arrived() -> None:
    """Not a `ChannelError`: trying again by itself would send the file twice."""
    meta = PretendMeta({FB_SEND: [{"message_id": "m.1"}, httpx.Response(503)]})
    with pytest.raises(RuntimeError):
        await channel(meta).send(MESSENGER, SARA, OutboundMessage("image", "Blue", PHOTO))


@pytest.mark.parametrize(
    ("account", "send", "answer"),
    [
        (WHATSAPP, WA_SEND, refusal(131047)),
        (MESSENGER, FB_SEND, refusal(10, 2018278)),
        (INSTAGRAM, IG_SEND, refusal(10, 2534022)),
    ],
)
async def test_outside_window(account: Account, send: str, answer: httpx.Response) -> None:
    who = AHMED if account is WHATSAPP else SARA
    with pytest.raises(WindowClosed):
        await channel(PretendMeta({send: answer})).send(account, who, text())


async def test_without_a_token_nothing_is_called() -> None:
    meta = PretendMeta()
    with pytest.raises(ChannelUnavailable):
        await channel(meta).send(Account("whatsapp", "1099"), AHMED, text())
    assert meta.calls == []


async def test_read_receipt() -> None:
    meta = PretendMeta({WA_SEND: {"success": True}})
    await channel(meta).mark_read(WHATSAPP, "wamid.1")
    assert meta.body() == {
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": "wamid.1",
    }
    await channel(meta).mark_read(INSTAGRAM, "1")
    assert len(meta.calls) == 1


async def test_whatsapp_media_needs_our_token() -> None:
    meta = PretendMeta(
        {
            "GET /v27.0/m1": {"url": "https://lookaside.fbsbx.com/f", "mime_type": "image/png"},
            "GET /f": httpx.Response(200, content=b"photo"),
        }
    )
    assert await channel(meta).get_media(WHATSAPP, "m1") == (b"photo", "image/png")
    assert meta.calls[1].headers["authorization"] == "Bearer token"


async def test_media_link_never_gets_our_token() -> None:
    photo = httpx.Response(200, content=b"photo", headers={"content-type": "image/jpeg"})
    meta = PretendMeta({"GET /f": photo})
    found = await channel(meta).get_media(INSTAGRAM, "https://cdn.example.com/f")
    assert found == (b"photo", "image/jpeg")
    assert "authorization" not in meta.calls[0].headers


async def test_names_of_instagram_and_messenger_customers() -> None:
    meta = PretendMeta({"GET /v27.0/555": {"name": "Sara K", "username": "sara.k"}})
    who = await channel(meta).get_profile(INSTAGRAM, "555")
    assert (who.name, who.username) == ("Sara K", "sara.k")
    meta = PretendMeta({"GET /v27.0/555": {"first_name": "Sara", "last_name": "K"}})
    assert (await channel(meta).get_profile(MESSENGER, "555")).name == "Sara K"
