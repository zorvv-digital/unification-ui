"""Scenarios of channels/webhooks, with the real adapter and sample deliveries."""

import copy
import json
from typing import Any
from uuid import UUID

import httpx
import pytest
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.meta.replay import replay
from app.modules.channels.models import ChannelAccount, WebhookEvent
from app.modules.contacts.models import Contact
from app.modules.inbox import jobs
from app.modules.inbox.models import Attachment, Conversation, Message
from app.modules.inbox.service import count_unread
from app.realtime.hub import realtime
from tests.chats import chats, leaves, messages, only_chat, reply
from tests.conftest import running_workers
from tests.helpers import eventually
from tests.meta import PretendMeta, connected, deliver, refusal, sample, signed, signed_request

URL = "/webhooks/meta"
NAME = {"GET /v27.0/555": {"name": "Sara K", "username": "sara.k"}}


async def rows(session: AsyncSession) -> int:
    return await session.scalar(select(func.count()).select_from(WebhookEvent))


async def test_match(meta: PretendMeta, client: httpx.AsyncClient) -> None:
    query = {"hub.mode": "subscribe", "hub.verify_token": "verify-me", "hub.challenge": "42"}
    response = await client.get(URL, params=query)
    assert (response.status_code, response.text) == (200, "42")


async def test_wrong_token(meta: PretendMeta, client: httpx.AsyncClient) -> None:
    for token in ("wrong", ""):
        query = {"hub.mode": "subscribe", "hub.verify_token": token, "hub.challenge": "42"}
        assert (await client.get(URL, params=query)).status_code == 403


async def test_bad_signature(
    meta: PretendMeta, client: httpx.AsyncClient, session: AsyncSession
) -> None:
    body = b'{"object":"page"}'
    for headers in ({}, signed(body, "other"), signed(b"{}")):
        response = await client.post(URL, content=body, headers=headers)
        assert response.status_code == 401
    assert await rows(session) == 0


async def test_without_meta_there_is_no_address(client: httpx.AsyncClient) -> None:
    """With the stand-in there is no secret, so nobody may deliver."""
    assert (await client.post(URL, content=b"{}", headers=signed(b"{}", ""))).status_code == 404


async def test_stored(meta: PretendMeta, client: httpx.AsyncClient, session: AsyncSession) -> None:
    body = json.dumps(sample("whatsapp_text")).encode()
    response = await client.post(URL, content=body, headers=signed(body))
    assert response.status_code == 200
    event = await session.scalar(select(WebhookEvent))
    assert event.payload == sample("whatsapp_text")
    assert event.processed_at is None
    job = await session.execute(text("SELECT task_name, args FROM procrastinate_jobs"))
    assert job.all() == [("inbox.process_event", {"event_id": str(event.id)})]


async def test_duplicate_delivery(
    meta: PretendMeta, client: httpx.AsyncClient, session: AsyncSession
) -> None:
    body = json.dumps(sample("whatsapp_text")).encode()
    for _ in range(2):
        response = await client.post(URL, content=body, headers=signed(body))
        assert response.status_code == 200
    assert await rows(session) == 1
    assert await session.scalar(text("SELECT count(*) FROM procrastinate_jobs")) == 1


async def test_a_character_that_postgres_refuses(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, omar
) -> None:
    await connected(a, "whatsapp", "1099")
    payload = sample("whatsapp_text")
    payload["entry"][0]["changes"][0]["value"]["messages"][0]["text"]["body"] = "Hi\x00 there"
    await deliver(client, payload)
    assert (await only_chat(omar, a))["last_message"]["text"] == "Hi there"


async def test_unknown_account(meta: PretendMeta, client: httpx.AsyncClient, a: str, omar) -> None:
    await connected(a, "whatsapp", "1099", status="disconnected")
    event = await deliver(client, sample("whatsapp_text"))
    assert event.processed_at is not None
    assert event.error == "unknown_account"
    assert await chats(omar, a) == []


async def test_unknown_field(meta: PretendMeta, client: httpx.AsyncClient) -> None:
    payload = sample("whatsapp_text")
    payload["entry"][0]["changes"][0]["field"] = "something_new"
    event = await deliver(client, payload)
    assert event.processed_at is not None
    assert event.error == "unhandled_field"


async def test_whatsapp_text(
    meta: PretendMeta, client: httpx.AsyncClient, session: AsyncSession, a: str, omar
) -> None:
    await connected(a, "whatsapp", "1099")
    event = await deliver(client, sample("whatsapp_text"))
    assert event.error is None
    chat = await only_chat(omar, a)
    assert (chat["channel"], chat["contact"]["name"]) == ("whatsapp", "Ahmed")
    [message] = await messages(omar, a, chat["id"])
    assert message["text"] == "Price of iPhone 16?"
    contact = await session.scalar(select(Contact))
    assert (contact.wa_id, contact.bsuid) == ("971509876543", "AE.77")
    assert (await session.scalar(select(Message))).external_id == "wamid.text"


async def test_instagram_text_brings_the_name(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, omar
) -> None:
    await connected(a, "instagram", "178")
    meta.answers = NAME
    await deliver(client, sample("instagram_text"))
    assert (await only_chat(omar, a))["contact"]["name"] == "Sara K"
    more = sample("instagram_text")
    more["entry"][0]["messaging"][0]["message"]["mid"] = "ig.2"
    await deliver(client, more)
    assert len(meta.calls) == 1  # asked once


async def test_a_message_without_a_name_still_arrives(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, omar
) -> None:
    await connected(a, "messenger", "1122")
    meta.answers = {"GET /v27.0/555": refusal(100)}
    await deliver(client, sample("messenger_text"))
    assert (await only_chat(omar, a))["last_message"]["text"] == "Is it open today?"


@pytest.mark.parametrize(
    ("type", "id", "first", "echo"),
    [
        ("whatsapp", "1099", "whatsapp_text", "whatsapp_phone_app_echo"),
        ("instagram", "178", "instagram_text", "instagram_echo"),
        ("messenger", "1122", "messenger_text", "messenger_echoes"),
    ],
)
async def test_phone_app_echo(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, omar, type, id, first, echo
) -> None:
    meta.answers = NAME
    await connected(a, type, id)
    await deliver(client, sample(first))
    await deliver(client, sample(echo))
    chat = await only_chat(omar, a)
    assert chat["waiting_since"] is None  # a person answered on the phone
    [answer, _] = await messages(omar, a, chat["id"])
    assert (answer["direction"], answer["sender"]["type"]) == ("out", "phone_app")


async def test_our_own_message_comes_back_as_an_echo(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, omar, session: AsyncSession
) -> None:
    """Instagram doesn't always say which app sent it. One bubble, whoever is faster."""
    await connected(a, "instagram", "178")
    meta.answers = NAME | {"POST /v27.0/178/messages": {"message_id": "ig.echo"}}
    question = sample("instagram_text")
    question["entry"][0]["messaging"][0]["timestamp"] = 4102444800000  # the window is open
    await deliver(client, question)
    chat = await only_chat(omar, a)
    answer = await reply(omar, a, chat["id"], "Yes, tomorrow")
    await deliver(client, sample("instagram_echo"))  # faster than Meta's answer to us
    assert len(await messages(omar, a, chat["id"])) == 3
    await leaves(answer)
    left = [m for m in await messages(omar, a, chat["id"]) if m["direction"] == "out"]
    assert [(m["sender"]["type"], m["status"]) for m in left] == [("person", "sent")]
    again = copy.deepcopy(sample("instagram_echo"))
    again["entry"][0]["time"] += 1
    await deliver(client, again)
    assert await session.scalar(select(func.count()).select_from(Message)) == 2


async def test_history_import(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, omar, session: AsyncSession
) -> None:
    account = await connected(
        a, "whatsapp", "1099", coexistence=True, history_import_status="pending"
    )
    await deliver(client, sample("whatsapp_history"))
    chat = await only_chat(omar, a)
    assert (chat["unread"], chat["waiting_since"]) == (0, None)
    assert await count_unread(session, UUID(a)) == 0
    placeholder, ours, first = await messages(omar, a, chat["id"])
    assert (first["text"], first["direction"]) == ("Do you have it?", "in")
    assert (ours["sender"]["type"], ours["status"]) == ("phone_app", "read")
    assert placeholder["type"] == "unsupported"
    conversation = await session.scalar(select(Conversation))
    assert conversation.created_at.year == 2025  # an old chat counts as old
    await session.refresh(account := await session.get(ChannelAccount, account.id))
    assert account.history_import_status == "running"

    await deliver(client, sample("whatsapp_history_file"))
    [file, *_] = await messages(omar, a, chat["id"])
    assert (file["type"], file["text"], file["attachment"]["status"]) == (
        "image",
        "Like this",
        "pending",
    )
    assert await session.scalar(select(func.count()).select_from(Attachment)) == 1

    await deliver(client, sample("whatsapp_history_done"))
    late = sample("whatsapp_history")
    late["entry"][0]["changes"][0]["value"]["history"][0]["threads"] = []
    await deliver(client, late)
    await session.refresh(account)
    assert account.history_import_status == "done"


async def test_a_new_message_after_the_history_is_unread(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, omar, session: AsyncSession
) -> None:
    await connected(a, "whatsapp", "1099")
    await deliver(client, sample("whatsapp_history"))
    await deliver(client, sample("whatsapp_text"))
    chat = await only_chat(omar, a)
    assert chat["unread"] == 1
    assert chat["waiting_since"] is not None
    assert await count_unread(session, UUID(a)) == 1


async def test_not_shared(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, session: AsyncSession
) -> None:
    account = await connected(a, "whatsapp", "1099", history_import_status="pending")
    await deliver(client, sample("whatsapp_history_not_shared"))
    account = await session.get(ChannelAccount, account.id)
    assert (account.history_import_status, account.status) == ("not_shared", "connected")


async def test_phonebook(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, omar, session: AsyncSession
) -> None:
    await connected(a, "whatsapp", "1099")
    await deliver(client, sample("whatsapp_phonebook"))
    [contact] = (await omar.get(f"/workspaces/{a}/contacts")).json()["items"]
    assert (contact["name"], contact["phone"]) == ("Pablo Morales", "+16505551234")
    change = {"name": "Pablo from the gym"}
    await omar.patch(f"/workspaces/{a}/contacts/{contact['id']}", change)
    again = sample("whatsapp_phonebook")
    again["entry"][0]["changes"][0]["value"]["state_sync"][0]["contact"]["full_name"] = "P."
    await deliver(client, again)
    [contact] = (await omar.get(f"/workspaces/{a}/contacts")).json()["items"]
    assert contact["name"] == "Pablo from the gym"  # the team's own name stays
    assert (await session.scalar(select(Contact))).source == "phonebook"


async def test_status_update(meta: PretendMeta, client: httpx.AsyncClient, a: str, omar) -> None:
    await connected(a, "messenger", "1122")
    meta.answers = NAME | {
        "POST /v27.0/1122/messages": [{"message_id": "m.8"}, {"message_id": "m.10"}]
    }
    question = sample("messenger_text")
    question["entry"][0]["messaging"][0]["timestamp"] = 4102444800000
    await deliver(client, question)
    chat = await only_chat(omar, a)
    for answer in ("One", "Two"):
        await leaves(await reply(omar, a, chat["id"], answer))

    async def ticks() -> list[str]:
        items = await messages(omar, a, chat["id"])
        return [item["status"] for item in items if item["direction"] == "out"]

    def about(**what: Any) -> dict:
        payload = sample("messenger_text")
        [item] = payload["entry"][0]["messaging"]
        del item["message"]
        item.update(what)
        return payload

    await deliver(client, about(delivery={"mids": ["m.8"], "watermark": 1}))
    assert await ticks() == ["sent", "delivered"]
    await deliver(client, about(read={"watermark": 1}))  # read long before these two
    assert await ticks() == ["sent", "delivered"]
    await deliver(client, about(read={"watermark": 4102444800000}))
    assert await ticks() == ["read", "read"]


async def test_handler_crash(
    meta: PretendMeta,
    client: httpx.AsyncClient,
    a: str,
    omar,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await connected(a, "whatsapp", "1099")
    body = json.dumps(sample("whatsapp_text")).encode()
    await client.post(URL, content=body, headers=signed(body))
    event = await session.scalar(select(WebhookEvent))
    works = jobs.ingest

    async def crash(*_: Any) -> None:
        raise RuntimeError("The customer wrote: secret")

    monkeypatch.setattr(jobs, "ingest", crash)
    async with running_workers():

        async def gave_up() -> bool:
            await session.refresh(event)
            return event.attempts == 3 and event.error is not None

        await eventually(gave_up)
        assert (event.error, event.processed_at) == ("RuntimeError", None)
        assert await chats(omar, a) == []

        monkeypatch.setattr(jobs, "ingest", works)
        assert await replay(None) == 1

        async def done() -> bool:
            await session.refresh(event)
            return event.processed_at is not None

        await eventually(done)
    assert event.error is None
    assert (await only_chat(omar, a))["last_message"]["text"] == "Price of iPhone 16?"
    assert await replay(None) == 0
    assert await replay(event.id) == 1


async def test_one_bad_part_doesnt_hold_up_the_others(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, omar, monkeypatch: pytest.MonkeyPatch
) -> None:
    await connected(a, "whatsapp", "1099")
    works = jobs.ingest

    async def crash_on_image(session, account, inbound) -> None:
        if inbound.type == "image":
            raise RuntimeError
        await works(session, account, inbound)

    monkeypatch.setattr(jobs, "ingest", crash_on_image)
    with pytest.raises(RuntimeError):
        await deliver(client, sample("whatsapp_kinds"))
    chat = await only_chat(omar, a)
    assert len(await messages(omar, a, chat["id"])) == 12


async def test_two_businesses(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, b: str, omar, bilal
) -> None:
    await connected(a, "whatsapp", "1099")
    await connected(b, "whatsapp", "2099")
    payload, other = sample("whatsapp_text"), sample("whatsapp_text")
    value = other["entry"][0]["changes"][0]["value"]
    value["metadata"]["phone_number_id"] = "2099"
    value["messages"][0] |= {"id": "wamid.b", "text": {"body": "For B"}}
    payload["entry"] += other["entry"]
    await deliver(client, payload)
    assert (await only_chat(omar, a))["last_message"]["text"] == "Price of iPhone 16?"
    assert (await only_chat(bilal, b))["last_message"]["text"] == "For B"


async def test_phone_app_not_used(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, session: AsyncSession, alerts: list
) -> None:
    account = await connected(a, "whatsapp", "1099", waba_id="1023")
    other = await connected(a, "whatsapp", "3099", waba_id="3023")
    await deliver(client, sample("whatsapp_phone_app_not_used"))
    account = await session.get(ChannelAccount, account.id)
    assert (account.status, account.lost_reason) == ("needs_reauth", "primary_inactivity")
    assert (await session.get(ChannelAccount, other.id)).status == "connected"
    assert alerts == [(a, "channel_disconnected", {"channel": "whatsapp"})]


async def test_back_again(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, session: AsyncSession
) -> None:
    account = await connected(
        a, "whatsapp", "1099", waba_id="1023", status="needs_reauth", lost_reason="x"
    )
    path = "/v27.0/1023/subscribed_apps"
    nobody, ours = {"data": []}, {"data": [{"whatsapp_business_api_data": {"id": "1234567890"}}]}
    meta.answers = {f"GET {path}": [nobody, nobody], f"POST {path}": {"success": True}}
    await deliver(client, sample("whatsapp_reconnected"))
    account = await session.get(ChannelAccount, account.id)
    assert account.status == "needs_reauth"  # Meta says it's back, but sends us nothing
    meta.answers[f"GET {path}"] = ours
    again = sample("whatsapp_reconnected")
    again["entry"][0]["time"] = 2
    await deliver(client, again)
    await session.refresh(account)
    assert (account.status, account.lost_reason) == ("connected", None)


async def test_messaging_limit(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, session: AsyncSession
) -> None:
    account = await connected(a, "whatsapp", "1099", waba_id="1023", handle="+971 50 123 4567")
    other = await connected(a, "whatsapp", "2099", waba_id="1023", handle="+971 50 765 4321")
    await deliver(client, sample("whatsapp_limit"))
    account = await session.get(ChannelAccount, account.id)
    assert account.messaging_limit_tier == "TIER_10K"
    assert (await session.get(ChannelAccount, other.id)).messaging_limit_tier is None


async def test_app_removed_in_instagram(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, session: AsyncSession, alerts: list
) -> None:
    account = await connected(a, "instagram", "178", meta_person_id="7")
    form = {"signed_request": signed_request("instagram-secret", {"user_id": "7"})}
    wrong = {"signed_request": signed_request("other", {"user_id": "7"})}
    assert (await client.post(f"{URL}/deauthorize", data=wrong)).status_code == 401
    assert alerts == []
    assert (await client.post(f"{URL}/deauthorize", data=form)).status_code == 200
    account = await session.get(ChannelAccount, account.id)
    assert (account.status, account.lost_reason) == ("needs_reauth", "access_removed")
    assert len(alerts) == 1


async def test_revoked(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, omar, session: AsyncSession, alerts: list
) -> None:
    """Meta answers a reply with 190. The open browsers hear it at once."""
    await connected(a, "messenger", "1122")
    meta.answers = NAME | {"POST /v27.0/1122/messages": refusal(190)}
    question = sample("messenger_text")
    question["entry"][0]["messaging"][0]["timestamp"] = 4102444800000
    await deliver(client, question)
    chat = await only_chat(omar, a)
    answer = await reply(omar, a, chat["id"])
    with realtime.subscribe(UUID(a)) as events:
        await leaves(answer)
        types = [events.get_nowait().type for _ in range(events.qsize())]
    assert "channel.updated" in types
    account = await session.scalar(select(ChannelAccount))
    assert (account.status, account.lost_reason) == ("needs_reauth", "token_invalid")
    assert len(alerts) == 1


async def test_the_text_of_a_file_is_not_a_second_message(
    meta: PretendMeta, client: httpx.AsyncClient, a: str, omar
) -> None:
    """Instagram gets the file and its text apart, and tells us about both."""
    await connected(a, "instagram", "178")
    meta.answers = NAME | {
        "POST /v27.0/178/messages": [{"message_id": "ig.file"}, {"message_id": "ig.echo"}]
    }
    question = sample("instagram_text")
    question["entry"][0]["messaging"][0]["timestamp"] = 4102444800000
    await deliver(client, question)
    chat = await only_chat(omar, a)
    png = {"file": ("blue.png", b"\x89PNG\r\n\x1a\n")}
    upload = (await omar.post(f"/workspaces/{a}/uploads", files=png)).json()["upload_id"]
    await leaves(await reply(omar, a, chat["id"], "Blue", type="image", upload_id=upload))
    await deliver(client, sample("instagram_echo"))
    left = [m for m in await messages(omar, a, chat["id"]) if m["direction"] == "out"]
    assert [(m["type"], m["text"], m["status"]) for m in left] == [("image", "Blue", "sent")]
