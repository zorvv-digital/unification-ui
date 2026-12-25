"""Scenarios: inbox/messages, incoming."""

import asyncio
from uuid import UUID

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.modules.channels.models import ChannelAccount, WebhookEvent
from app.modules.contacts.models import Contact
from app.modules.inbox.jobs import download_failed, download_media
from app.modules.inbox.models import Attachment, Conversation, Message
from tests.chats import (
    DAY,
    HOUR,
    account_of,
    ago,
    chats,
    customer,
    leaves,
    messages,
    only_chat,
    receive,
    reply,
)
from tests.people import Person


async def count(session: AsyncSession, table: type) -> int:
    return await session.scalar(select(func.count()).select_from(table))


async def test_first_message(omar: Person, a: str) -> None:
    await (await customer(a, "whatsapp", "Sara")).writes("Is the blue one available?")
    chat = await only_chat(omar, a)
    assert (chat["channel"], chat["contact"]["name"], chat["unread"]) == ("whatsapp", "Sara", 1)
    assert chat["last_message"]["text"] == "Is the blue one available?"
    assert chat["last_message"]["direction"] == "in"
    [message] = await messages(omar, a, chat["id"])
    assert (message["text"], message["direction"]) == ("Is the blue one available?", "in")
    assert (message["status"], message["sender"]["type"]) == ("received", "customer")
    contact = (await omar.get(f"/workspaces/{a}/contacts/{chat['contact']['id']}")).json()
    assert contact["conversation_id"] == chat["id"]


async def test_same_event_twice(omar: Person, a: str, session: AsyncSession) -> None:
    sara = await customer(a)
    await sara.writes("Hi", external_id="m1")
    await sara.writes("Hi", external_id="m1")
    assert await count(session, Message) == 1
    assert (await only_chat(omar, a))["unread"] == 1


async def test_same_event_twice_at_once(omar: Person, a: str, session: AsyncSession) -> None:
    sara = await customer(a)
    await asyncio.gather(*(sara.writes("Hi", external_id="m1") for _ in range(5)))
    assert [await count(session, t) for t in (Contact, Conversation, Message)] == [1, 1, 1]


@pytest.mark.parametrize("channel", ["whatsapp", "instagram", "messenger"])
async def test_each_channel(omar: Person, a: str, channel: str) -> None:
    await (await customer(a, channel)).writes("Hi")
    assert (await only_chat(omar, a))["channel"] == channel


async def test_image(omar: Person, a: str, session: AsyncSession) -> None:
    await get_storage().save("from-meta.jpg", b"picture", "image/jpeg")
    await (await customer(a)).writes(
        "Like this", type="image", media={"ref": "from-meta.jpg", "mime": "image/jpeg"}
    )
    chat = await only_chat(omar, a)
    [message] = await messages(omar, a, chat["id"])
    assert message["type"] == "image"
    assert message["text"] == "Like this"
    assert (message["attachment"]["status"], message["attachment"]["url"]) == ("pending", None)

    await download_media(str(await session.scalar(select(Attachment.id))))
    [message] = await messages(omar, a, chat["id"])
    assert (message["attachment"]["status"], message["attachment"]["size_bytes"]) == ("stored", 7)
    link = message["attachment"]["url"]
    assert a in link, "our own copy"
    assert (await omar.client.get(link)).content == b"picture"


async def test_file_that_cant_be_loaded(omar: Person, a: str, session: AsyncSession) -> None:
    await (await customer(a)).writes(
        type="document", media={"ref": "gone.pdf", "mime": "application/pdf", "filename": "a.pdf"}
    )
    attachment_id = str(await session.scalar(select(Attachment.id)))
    with pytest.raises(FileNotFoundError):
        await download_media(attachment_id)
    await download_failed(attachment_id)
    chat = await only_chat(omar, a)
    [message] = await messages(omar, a, chat["id"])
    assert message["attachment"]["status"] == "failed"
    assert message["attachment"]["name"] == "a.pdf"


async def test_the_jobs_do_it_by_themselves(omar: Person, a: str, workers: None) -> None:
    from tests.helpers import eventually

    await get_storage().save("from-meta.jpg", b"picture", "image/jpeg")
    await (await customer(a)).writes(
        type="image", media={"ref": "from-meta.jpg", "mime": "image/jpeg"}
    )
    chat = await only_chat(omar, a)

    async def stored() -> bool:
        [message] = await messages(omar, a, chat["id"])
        return message["attachment"]["status"] == "stored"

    await eventually(stored)


async def test_location(omar: Person, a: str) -> None:
    await (await customer(a)).writes(
        type="location", location={"latitude": 25.2, "longitude": 55.27}
    )
    chat = await only_chat(omar, a)
    assert chat["last_message"]["text"] == "Location"
    [message] = await messages(omar, a, chat["id"])
    assert message["location"] == {"latitude": 25.2, "longitude": 55.27}


async def test_reaction_and_quote(omar: Person, a: str) -> None:
    sara = await customer(a)
    first = await sara.writes("Hi", at=ago(HOUR))
    await sara.writes("👍", type="reaction", reply_to_external_id=first)
    chat = await only_chat(omar, a)
    reaction, original = await messages(omar, a, chat["id"])
    assert (reaction["type"], reaction["text"]) == ("reaction", "👍")
    assert reaction["reply_to"] == {"id": original["id"], "text": "Hi"}


async def test_unsupported(omar: Person, a: str) -> None:
    await (await customer(a)).writes(type="unsupported")
    chat = await only_chat(omar, a)
    assert (await messages(omar, a, chat["id"]))[0]["type"] == "unsupported"


async def test_deleted_by_the_customer(omar: Person, a: str) -> None:
    sara = await customer(a)
    first = await sara.writes("My address is …", at=ago(HOUR))
    await sara.writes("Sorry", reply_to_external_id=first)
    await sara.deletes(first)
    chat = await only_chat(omar, a)
    second, deleted = await messages(omar, a, chat["id"])
    assert deleted["text"] is None
    assert second["reply_to"] == {"id": deleted["id"], "text": None}


async def test_answer_from_the_phone_app(omar: Person, a: str) -> None:
    sara = await customer(a)
    await sara.writes("Hi", at=ago(HOUR))
    await sara.writes("We're open", from_phone_app=True)
    chat = await only_chat(omar, a)
    message = (await messages(omar, a, chat["id"]))[0]
    assert (message["direction"], message["sender"]["type"]) == ("out", "phone_app")
    assert chat["waiting_since"] is None, "it counts as a reply"
    assert chat["unread"] == 1, "only the customer's"


async def test_old_message_doesnt_become_the_newest(omar: Person, a: str) -> None:
    sara = await customer(a)
    await sara.writes("New")
    await sara.writes("Old", at=ago(3 * DAY))
    chat = await only_chat(omar, a)
    assert chat["last_message"]["text"] == "New"
    assert chat["reply"]["state"] == "open"
    assert [m["text"] for m in await messages(omar, a, chat["id"])] == ["New", "Old"]


async def test_deleted_contact_writes_again(omar: Person, a: str) -> None:
    """Scenario: contacts/records, Returns."""
    sara = await customer(a)
    await sara.writes("Before", at=ago(DAY))
    chat = await only_chat(omar, a)
    await omar.delete(f"/workspaces/{a}/contacts/{chat['contact']['id']}")
    assert await chats(omar, a) == []
    assert (await omar.get(f"/workspaces/{a}/conversations/{chat['id']}")).status_code == 404

    await sara.writes("Again")
    assert (await only_chat(omar, a))["id"] == chat["id"]
    assert [m["text"] for m in await messages(omar, a, chat["id"])] == ["Again", "Before"]


async def test_stop_reaches_the_contact(omar: Person, a: str) -> None:
    sara = await customer(a)
    await sara.writes("Hi")
    contact_id = (await only_chat(omar, a))["contact"]["id"]
    path = f"/workspaces/{a}/contacts/{contact_id}"
    await omar.patch(path, {"agreed_to_offers": True})
    await sara.writes("STOP")
    assert (await omar.get(path)).json()["agreed_to_offers"] is False


async def test_ticks_out_of_order(omar: Person, a: str) -> None:
    sara = await customer(a)
    await sara.writes("Hi")
    chat = await only_chat(omar, a)
    external_id = await leaves(await reply(omar, a, chat["id"]))
    ticks = []
    for status in ("sent", "read", "delivered"):
        await sara.status(external_id, status)
        ticks.append((await messages(omar, a, chat["id"]))[0]["status"])
    assert ticks == ["sent", "read", "read"]


async def test_failed_later(omar: Person, a: str) -> None:
    """WhatsApp first takes a message and refuses it seconds later."""
    sara = await customer(a)
    await sara.writes("Hi")
    chat = await only_chat(omar, a)
    external_id = await leaves(await reply(omar, a, chat["id"]))
    await sara.status(external_id, "failed", error_code="recipient_invalid")
    message = (await messages(omar, a, chat["id"]))[0]
    assert message["status"] == "failed"
    assert message["error"]["message"] == "Not sent: WhatsApp can't reach this person."


async def test_unknown_account(session: AsyncSession, omar: Person, a: str) -> None:
    sara = await customer(a)
    account = await session.get_one(ChannelAccount, sara.account.id)
    account.status = "disconnected"
    await session.commit()
    await sara.writes("Hi")
    assert await chats(omar, a) == []
    event = await session.scalar(select(WebhookEvent))
    assert (event.error, event.processed_at is not None) == ("unknown_account", True)


async def test_several_businesses_in_one_event(omar: Person, a: str, bilal: Person, b: str) -> None:
    def message(account: ChannelAccount, text: str) -> dict:
        return {
            "account_type": "instagram",
            "account_external_id": account.external_id,
            "external_id": text,
            "customer": {"external_id": "17"},
            "type": "text",
            "text": text,
            "sent_at": ago(HOUR),
        }

    accounts = await account_of(a, "instagram"), await account_of(b, "instagram")
    await receive(messages=[message(accounts[0], "to A"), message(accounts[1], "to B")])
    assert (await only_chat(omar, a))["last_message"]["text"] == "to A"
    assert (await only_chat(bilal, b))["last_message"]["text"] == "to B"


async def test_one_person_with_two_numbers_of_the_business(
    omar: Person, a: str, session: AsyncSession
) -> None:
    """T1: one contact, one chat per connected number."""
    sara = await customer(a)
    second = ChannelAccount(
        workspace_id=UUID(a), type="whatsapp", external_id="second", display_name="Shop 2"
    )
    session.add(second)
    await session.commit()
    await sara.writes("One")
    sara.account = second
    await sara.writes("Two")
    assert len(await chats(omar, a)) == 2
    assert await count(session, Contact) == 1
