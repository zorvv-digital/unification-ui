"""Scenarios: inbox/messages (sending, notes) and inbox/reply-window."""

import asyncio
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_channel
from app.core.errors import ApiError
from app.modules.channels.models import ChannelAccount
from app.modules.inbox.jobs import send_failed, send_message
from app.modules.inbox.models import Conversation, Message
from app.modules.inbox.reply_window import reply_state
from app.modules.inbox.schemas import NewMessage
from app.modules.inbox.sending import send
from app.modules.inbox.service import last_person_activity
from app.ports.channel import ChannelUnavailable, RateLimited, RecipientInvalid, TokenInvalid
from tests.chats import DAY, HOUR, ago, customer, leaves, messages, only_chat, reply, sent
from tests.helpers import eventually
from tests.people import Person, add_member

NOW = datetime(2026, 12, 25, 12, tzinfo=UTC)
PDF, PNG = b"%PDF-1.7 prices", b"\x89PNG\r\n\x1a\n picture"


@pytest.mark.parametrize(
    ("hours", "whatsapp", "others"),
    [
        (0, "open", "open"),
        (24, "open", "open"),
        (24.01, "template_only", "person_only"),
        (7 * 24, "template_only", "person_only"),
        (7 * 24 + 0.01, "template_only", "closed"),
    ],
)
def test_reply_state(hours: float, whatsapp: str, others: str) -> None:
    last = NOW - hours * HOUR
    assert reply_state("whatsapp", last, NOW)[0] == whatsapp
    assert reply_state("instagram", last, NOW)[0] == others
    assert reply_state("messenger", last, NOW)[0] == others


def test_until_when() -> None:
    assert reply_state("whatsapp", NOW, NOW) == ("open", NOW + DAY)
    assert reply_state("instagram", NOW - 2 * DAY, NOW) == ("person_only", NOW + 5 * DAY)
    assert reply_state("instagram", NOW - 8 * DAY, NOW) == ("closed", None)
    assert reply_state("whatsapp", None, NOW) == ("template_only", None)


async def chat_with(who: Person, wid: str, channel: str = "whatsapp", at=None) -> dict:
    await (await customer(wid, channel)).writes("Hi", at=at)
    return await only_chat(who, wid)


async def test_inside_the_window(omar: Person, a: str) -> None:
    chat = await chat_with(omar, a)
    answer = await reply(omar, a, chat["id"], "We have it", client_id="c-1")
    assert answer.status_code == 202, answer.text
    message = answer.json()
    assert (message["status"], message["client_id"]) == ("queued", "c-1")
    assert (message["sender"]["type"], message["sender"]["name"]) == ("person", "Omar")
    assert sent() == [], "the job sends it"

    await leaves(answer)
    [(account, recipient, outbound)] = sent()
    assert account.type == "whatsapp"
    assert recipient.wa_id
    assert (outbound.text, outbound.human_agent) == ("We have it", False)
    assert (await messages(omar, a, chat["id"]))[0]["status"] == "sent"


async def test_restart(omar: Person, a: str) -> None:
    lina = await customer(a)
    await lina.writes("Hi", at=ago(3 * DAY))
    chat = await only_chat(omar, a)
    assert chat["reply"] == {"state": "template_only", "until": None}
    await lina.writes("Still there?")
    assert (await only_chat(omar, a))["reply"]["state"] == "open"
    assert (await reply(omar, a, chat["id"])).status_code == 202


@pytest.mark.parametrize("channel", ["instagram", "messenger"])
async def test_person_on_day_3(omar: Person, a: str, channel: str) -> None:
    chat = await chat_with(omar, a, channel, ago(2.5 * DAY))
    assert chat["reply"]["state"] == "person_only"
    await leaves(await reply(omar, a, chat["id"]))
    assert sent()[0][2].human_agent is True


async def test_ai_on_day_3(omar: Person, a: str, session: AsyncSession) -> None:
    chat = await chat_with(omar, a, "instagram", ago(2.5 * DAY))
    conversation = await session.get_one(Conversation, UUID(chat["id"]))
    new = NewMessage(type="text", text="Hi", client_id="1")
    with pytest.raises(ApiError) as error:
        await send(session, conversation, new, "ai")
    assert error.value.body["error"] == "window_closed"
    assert len(await messages(omar, a, chat["id"])) == 1


async def test_ai_inside_the_window(omar: Person, a: str, session: AsyncSession) -> None:
    chat = await chat_with(omar, a, "instagram")
    conversation = await session.get_one(Conversation, UUID(chat["id"]))
    message = await send(
        session, conversation, NewMessage(type="text", text="Hi", client_id="1"), "ai"
    )
    await send_message(str(message.id))
    assert sent()[0][2].human_agent is False
    after = await only_chat(omar, a)
    assert after["waiting_since"] is None
    assert after["assigned_to"] is None, "the AI doesn't take the chat"


async def test_ai_message_never_gets_the_tag(omar: Person, a: str, session: AsyncSession) -> None:
    """Queued inside 24 hours, but it leaves after: a person could still send it, the AI can't."""
    chat = await chat_with(omar, a, "instagram")
    conversation = await session.get_one(Conversation, UUID(chat["id"]))
    message = await send(
        session, conversation, NewMessage(type="text", text="Hi", client_id="1"), "ai"
    )
    conversation.last_inbound_at = ago(25 * HOUR)
    await session.commit()
    await send_message(str(message.id))
    assert sent() == []


async def test_day_8(omar: Person, a: str) -> None:
    chat = await chat_with(omar, a, "instagram", ago(8 * DAY))
    assert chat["reply"] == {"state": "closed", "until": None}
    answer = await reply(omar, a, chat["id"])
    assert (answer.status_code, answer.json()["error"]) == (409, "window_closed")
    assert answer.json()["message"] == "7 days passed. You can reply when Sara messages again."


async def test_free_text(omar: Person, a: str) -> None:
    """WhatsApp after 24 hours."""
    chat = await chat_with(omar, a, "whatsapp", ago(25 * HOUR))
    answer = await reply(omar, a, chat["id"])
    assert (answer.status_code, answer.json()["error"]) == (409, "window_closed")
    assert answer.json()["message"] == (
        "24 hours passed. WhatsApp allows only an approved template now."
    )
    assert len(await messages(omar, a, chat["id"])) == 1


async def test_closes_in_the_queue(omar: Person, a: str, session: AsyncSession) -> None:
    chat = await chat_with(omar, a)
    answer = await reply(omar, a, chat["id"])
    await session.execute(update(Conversation).values(last_inbound_at=ago(25 * HOUR)))
    await session.commit()
    await leaves(answer)
    assert sent() == []
    message = (await messages(omar, a, chat["id"]))[0]
    assert (message["status"], message["error"]["code"]) == ("failed", "window_closed")


async def test_two_businesses(omar: Person, a: str, bilal: Person, b: str) -> None:
    await (await customer(b, name="Sara")).writes("Hi", at=ago(3 * DAY))
    await (await customer(a, name="Sara")).writes("Hi")
    assert (await only_chat(omar, a))["reply"]["state"] == "open"
    assert (await only_chat(bilal, b))["reply"]["state"] == "template_only"


async def test_quote(omar: Person, a: str) -> None:
    lina = await customer(a)
    external_id = await lina.writes("Is the blue one available?")
    chat = await only_chat(omar, a)
    [question] = await messages(omar, a, chat["id"])
    answer = await reply(omar, a, chat["id"], "Yes", reply_to_id=question["id"])
    assert answer.json()["reply_to"] == {
        "id": question["id"],
        "text": "Is the blue one available?",
    }
    await leaves(answer)
    assert sent()[0][2].reply_to_external_id == external_id


async def test_quote_from_another_chat(omar: Person, a: str) -> None:
    await (await customer(a, "instagram")).writes("Hi")
    other = await only_chat(omar, a)
    [message] = await messages(omar, a, other["id"])
    await (await customer(a, "whatsapp")).writes("Hi")
    [chat] = (await omar.get(f"/workspaces/{a}/conversations", channel="whatsapp")).json()["items"]
    answer = await reply(omar, a, chat["id"], reply_to_id=message["id"])
    assert answer.status_code == 422


async def test_double_click(omar: Person, a: str) -> None:
    chat = await chat_with(omar, a)
    answers = await asyncio.gather(
        *(reply(omar, a, chat["id"], client_id="same") for _ in range(4))
    )
    assert {answer.status_code for answer in answers} == {202}
    assert len({answer.json()["id"] for answer in answers}) == 1
    assert len(await messages(omar, a, chat["id"])) == 2


async def upload(who: Person, wid: str, name: str = "Prices.pdf", data: bytes = PDF):
    return await who.post(f"/workspaces/{wid}/uploads", files={"file": (name, data)})


@pytest.mark.parametrize(
    ("type", "name", "data", "mime"),
    [
        ("document", "Prices.pdf", PDF, "application/pdf"),
        ("image", "blue.png", PNG, "image/png"),
    ],
)
async def test_file(omar: Person, a: str, type: str, name: str, data: bytes, mime: str) -> None:
    chat = await chat_with(omar, a)
    uploaded = await upload(omar, a, name, data)
    assert uploaded.status_code == 201, uploaded.text
    assert (
        uploaded.json().items()
        >= {
            "name": name,
            "mime": mime,
            "size_bytes": len(data),
        }.items()
    )
    upload_id = uploaded.json()["upload_id"]
    answer = await reply(omar, a, chat["id"], "Here", type=type, upload_id=upload_id)
    assert answer.status_code == 202, answer.text
    attachment = answer.json()["attachment"]
    assert (attachment["name"], attachment["status"]) == (name, "stored")
    assert (await omar.client.get(attachment["url"])).content == data

    await leaves(answer)
    outbound = sent()[0][2]
    assert (outbound.type, outbound.text) == (type, "Here")
    file = outbound.file
    assert (file.data, file.mime, file.filename) == (data, mime, name)

    again = await reply(omar, a, chat["id"], type=type, upload_id=upload_id)
    assert again.status_code == 422, "an upload is sent once"


async def test_upload_too_big_or_wrong(omar: Person, a: str) -> None:
    assert (await upload(omar, a, "a.png", PNG + bytes(5 * 1024 * 1024))).status_code == 413
    assert (await upload(omar, a, "a.exe", b"MZ")).status_code == 422


async def test_upload_of_another_type_person_or_business(
    sara: Person, omar: Person, a: str, bilal: Person, b: str
) -> None:
    chat = await chat_with(omar, a)
    pdf = (await upload(omar, a)).json()["upload_id"]
    saras = (await upload(sara, a)).json()["upload_id"]
    theirs = (await upload(bilal, b)).json()["upload_id"]
    for type, id in (("image", pdf), ("document", saras), ("document", theirs)):
        answer = await reply(omar, a, chat["id"], type=type, upload_id=id)
        assert (answer.status_code, list(answer.json()["fields"])) == (422, ["upload_id"])


@pytest.mark.parametrize("body", [{"text": None}, {"type": "image"}])
async def test_something_is_missing(omar: Person, a: str, body: dict) -> None:
    chat = await chat_with(omar, a)
    assert (await reply(omar, a, chat["id"], **{"text": "Hi", **body})).status_code == 422


async def test_failed(omar: Person, a: str) -> None:
    chat = await chat_with(omar, a, "instagram")
    get_channel().failures.append(RecipientInvalid())
    answer = await reply(omar, a, chat["id"])
    await leaves(answer)
    message = (await messages(omar, a, chat["id"]))[0]
    assert message["status"] == "failed"
    assert message["error"] == {
        "code": "recipient_invalid",
        "message": "Not sent: Instagram can't reach this person.",
    }

    path = f"/workspaces/{a}/messages/{message['id']}/retry"
    retried = await omar.post(path)
    assert (retried.status_code, retried.json()["status"]) == (202, "queued")
    assert retried.json()["error"] is None
    await leaves(retried)
    assert (await messages(omar, a, chat["id"]))[0]["status"] == "sent"
    assert (await omar.post(path)).status_code == 409, "only a failed one"


async def test_retry_when_the_window_closed(omar: Person, a: str, session: AsyncSession) -> None:
    chat = await chat_with(omar, a)
    answer = await reply(omar, a, chat["id"], "fail")
    await leaves(answer)
    await session.execute(update(Conversation).values(last_inbound_at=ago(25 * HOUR)))
    await session.commit()
    retried = await omar.post(f"/workspaces/{a}/messages/{answer.json()['id']}/retry")
    assert (retried.status_code, retried.json()["error"]) == (409, "window_closed")


async def test_retry_in_another_business(omar: Person, a: str, bilal: Person, b: str) -> None:
    chat = await chat_with(bilal, b)
    answer = await reply(bilal, b, chat["id"], "fail")
    await leaves(answer)
    path = f"/workspaces/{a}/messages/{answer.json()['id']}/retry"
    assert (await omar.post(path)).status_code == 404


@pytest.mark.parametrize("error", [RateLimited(), ChannelUnavailable()], ids=repr)
async def test_platform_busy_is_tried_again(
    omar: Person, a: str, workers: None, error: Exception
) -> None:
    chat = await chat_with(omar, a)
    get_channel().failures.extend([error, error])
    await reply(omar, a, chat["id"])
    await eventually(lambda: len(sent()) == 1)


async def test_no_answer_is_not_sent_again(omar: Person, a: str) -> None:
    """It may have arrived: a second one would reach the customer twice."""
    chat = await chat_with(omar, a)
    get_channel().failures.append(TimeoutError())
    await leaves(await reply(omar, a, chat["id"]))
    assert (await messages(omar, a, chat["id"]))[0]["error"]["code"] == "unknown"


async def test_platform_down_for_long(omar: Person, a: str, workers: None) -> None:
    chat = await chat_with(omar, a)
    get_channel().failures.extend([ChannelUnavailable()] * 3)
    await reply(omar, a, chat["id"])

    async def failed() -> bool:
        return (await messages(omar, a, chat["id"]))[0]["status"] == "failed"

    await eventually(failed)
    error = (await messages(omar, a, chat["id"]))[0]["error"]
    assert error["message"] == "Not sent: WhatsApp isn't available right now."


async def test_cut_off_midway_is_not_sent_again(omar: Person, a: str) -> None:
    chat = await chat_with(omar, a)
    answer = await reply(omar, a, chat["id"])
    await send_failed(answer.json()["id"])  # what the job does after a crash
    error = (await messages(omar, a, chat["id"]))[0]["error"]
    assert error == {
        "code": "unknown",
        "message": "Not sent: something went wrong. Check the chat on the phone before you retry.",
    }


async def test_messages_leave_in_order(omar: Person, a: str, workers: None) -> None:
    chat = await chat_with(omar, a)
    get_channel().failures.append(ChannelUnavailable())  # the first one is tried twice
    for number in range(5):
        await reply(omar, a, chat["id"], str(number))
    await eventually(lambda: len(sent()) == 5)
    assert [message.text for _, _, message in sent()] == ["0", "1", "2", "3", "4"]


async def test_token_invalid(omar: Person, a: str, session: AsyncSession) -> None:
    chat = await chat_with(omar, a, "instagram")
    get_channel().failures.append(TokenInvalid())
    await leaves(await reply(omar, a, chat["id"]))
    assert (await only_chat(omar, a))["channel_status"] == "disconnected"
    answer = await reply(omar, a, chat["id"])
    assert (answer.status_code, answer.json()["error"]) == (409, "channel_disconnected")
    message = "Instagram is disconnected. Reconnect it in Channels."
    assert answer.json()["message"] == message


async def test_disconnected_while_queued(omar: Person, a: str, session: AsyncSession) -> None:
    chat = await chat_with(omar, a)
    answer = await reply(omar, a, chat["id"])
    await session.execute(update(ChannelAccount).values(status="disconnected"))
    await session.commit()
    await leaves(answer)
    assert sent() == []
    assert (await messages(omar, a, chat["id"]))[0]["error"]["code"] == "channel_disconnected"


async def test_not_allowed(omar: Person, a: str, people) -> None:
    chat = await chat_with(omar, a)
    lina = people("Lina")
    await add_member(a, lina, ["chats.view_history"])
    path = f"/workspaces/{a}/conversations/{chat['id']}"
    for response in (
        await reply(lina, a, chat["id"]),
        await upload(lina, a),
        await lina.post(f"{path}/typing"),
        await lina.post(f"{path}/waiting/done"),
        await lina.put(f"{path}/converted", {"converted": True}),
        await lina.post(f"/workspaces/{a}/messages/{uuid4()}/retry"),
    ):
        assert (response.status_code, response.json()["error"]) == (403, "forbidden")


async def test_note(omar: Person, a: str, people, session: AsyncSession) -> None:
    chat = await chat_with(omar, a, at=ago(30 * DAY))
    lina = people("Lina")
    await add_member(a, lina, ["chats.view_history"])  # may not reply, may write a note
    path = f"/workspaces/{a}/conversations/{chat['id']}/notes"
    answer = await lina.post(path, {"text": "Wants a discount"})
    assert answer.status_code == 201, answer.text
    assert (answer.json()["direction"], answer.json()["sender"]["name"]) == ("note", "Lina")
    assert (await messages(omar, a, chat["id"]))[0]["text"] == "Wants a discount"
    # Nothing goes to the platform, even when someone tries.
    await send_message(answer.json()["id"])
    assert sent() == []
    assert (await omar.post(f"/workspaces/{a}/messages/{answer.json()['id']}/retry")).status_code
    jobs = await session.scalar(
        select(func.count())
        .select_from(Message)
        .where(Message.direction == "note", Message.external_id.is_not(None))
    )
    assert jobs == 0


async def test_a_note_cant_be_quoted_to_the_customer(omar: Person, a: str) -> None:
    chat = await chat_with(omar, a)
    path = f"/workspaces/{a}/conversations/{chat['id']}/notes"
    note = (await omar.post(path, {"text": "Difficult"})).json()
    assert (await reply(omar, a, chat["id"], reply_to_id=note["id"])).status_code == 422


async def test_typing_recorded(omar: Person, a: str, session: AsyncSession) -> None:
    chat = await chat_with(omar, a)
    conversation = await session.get_one(Conversation, UUID(chat["id"]))
    assert await last_person_activity(session, conversation) is None
    before = datetime.now(UTC)
    typing = await omar.post(f"/workspaces/{a}/conversations/{chat['id']}/typing")
    assert typing.status_code == 204
    await session.refresh(conversation)
    typed = await last_person_activity(session, conversation)
    assert typed >= before
    await reply(omar, a, chat["id"])
    assert await last_person_activity(session, conversation) > typed


async def test_replying_takes_an_unassigned_chat(sara: Person, omar: Person, a: str) -> None:
    chat = await chat_with(omar, a)
    await reply(sara, a, chat["id"])
    assert (await only_chat(omar, a))["assigned_to"]["name"] == "Sara"
    await reply(omar, a, chat["id"])
    assert (await only_chat(omar, a))["assigned_to"]["name"] == "Sara", "it stays theirs"
