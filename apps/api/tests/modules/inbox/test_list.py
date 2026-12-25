"""Scenarios: inbox/chat-list."""

from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inbox.service import count_ai_replies, count_conversions, count_unread
from tests.chats import (
    DAY,
    HOUR,
    ago,
    chats,
    customer,
    leaves,
    messages,
    only_chat,
    reply,
)
from tests.people import Person, add_member


async def names(who: Person, wid: str, **query) -> set[str]:
    return {chat["contact"]["name"] for chat in await chats(who, wid, **query)}


async def test_three_channels(omar: Person, a: str) -> None:
    for minutes, channel in enumerate(("whatsapp", "instagram", "messenger")):
        await (await customer(a, channel)).writes("Hi", at=ago(minutes * HOUR))
    listed = [chat["channel"] for chat in await chats(omar, a)]
    assert listed == ["whatsapp", "instagram", "messenger"]


async def test_old_chats_hidden(omar: Person, a: str, people) -> None:
    await (await customer(a, name="Old")).writes("Hi", at=ago(DAY))
    lina, nora = people("Lina"), people("Nora")
    await add_member(a, lina, ["chats.reply"])
    await add_member(a, nora, ["chats.view_history"])
    await (await customer(a, name="New")).writes("Hi")

    assert await names(lina, a) == {"New"}
    assert await names(nora, a) == {"New", "Old"}
    [old] = [chat for chat in await chats(omar, a) if chat["contact"]["name"] == "Old"]
    path = f"/workspaces/{a}/conversations/{old['id']}"
    assert (await lina.get(path)).status_code == 404
    assert (await lina.get(f"{path}/messages")).status_code == 404
    assert (await reply(lina, a, old["id"])).status_code == 404
    assert (await lina.post(f"{path}/claim")).status_code == 404
    contact = (await lina.get(f"/workspaces/{a}/contacts/{old['contact']['id']}")).json()
    assert contact["conversation_id"] is None


async def test_phone_hidden(omar: Person, a: str, people) -> None:
    sara = await customer(a, name="Sara")
    await sara.writes("Hi")
    lina = people("Lina")
    await add_member(a, lina, ["chats.view_history"])
    digits = sara.ids["wa_id"][-6:]
    assert digits in (await only_chat(omar, a))["contact"]["phone"]
    assert digits not in (await only_chat(lina, a))["contact"]["phone"]


async def test_combined(sara: Person, omar: Person, a: str) -> None:
    await (await customer(a, "instagram", "Read")).writes("Hi")
    await (await customer(a, "instagram", "Unread")).writes("Hi")
    await (await customer(a, "whatsapp", "Other")).writes("Hi")
    [read] = [chat for chat in await chats(omar, a) if chat["contact"]["name"] == "Read"]
    done = await omar.post(f"/workspaces/{a}/conversations/{read['id']}/read")
    assert done.status_code == 204
    assert await names(omar, a, channel="instagram", unread=True) == {"Unread"}


async def test_unread_is_per_person(sara: Person, omar: Person, a: str) -> None:
    lina = await customer(a, name="Lina")
    await lina.writes("One")
    await lina.writes("Two")
    chat = await only_chat(omar, a)
    assert (chat["unread"], (await only_chat(sara, a))["unread"]) == (2, 2)
    await omar.post(f"/workspaces/{a}/conversations/{chat['id']}/read")
    assert ((await only_chat(omar, a))["unread"], (await only_chat(sara, a))["unread"]) == (0, 2)
    await lina.writes("Three")
    assert (await only_chat(omar, a))["unread"] == 1


async def test_filter_assigned(omar: Person, a: str) -> None:
    await (await customer(a, name="Mine")).writes("Hi")
    await (await customer(a, name="Free")).writes("Hi")
    [mine] = [chat for chat in await chats(omar, a) if chat["contact"]["name"] == "Mine"]
    claimed = (await omar.post(f"/workspaces/{a}/conversations/{mine['id']}/claim")).json()
    member_id = claimed["assigned_to"]["id"]
    assert await names(omar, a, assigned=member_id) == {"Mine"}
    assert await names(omar, a, assigned=str(uuid4())) == set()


async def test_filter_waiting(omar: Person, a: str) -> None:
    await (await customer(a, name="Waits")).writes("Hi")
    await (await customer(a, name="Done")).writes("Hi")
    [done] = [chat for chat in await chats(omar, a) if chat["contact"]["name"] == "Done"]
    await omar.post(f"/workspaces/{a}/conversations/{done['id']}/waiting/done")
    assert await names(omar, a, waiting=True) == {"Waits"}


async def test_filter_whatsapp_24_hours_closed(omar: Person, a: str) -> None:
    await (await customer(a, "whatsapp", "Closed")).writes("Hi", at=ago(25 * HOUR))
    await (await customer(a, "whatsapp", "Open")).writes("Hi", at=ago(23 * HOUR))
    await (await customer(a, "instagram", "Instagram")).writes("Hi", at=ago(25 * HOUR))
    assert await names(omar, a, wa_closed=True) == {"Closed"}


async def test_filter_date(omar: Person, a: str) -> None:
    for days in range(4):
        await (await customer(a, name=f"{days}")).writes("Hi", at=ago(days * DAY))
    dubai = timedelta(hours=4)
    day = {days: str((ago(days * DAY) + dubai).date()) for days in range(4)}
    query = {"from": day[2], "to": day[1]}
    assert await names(omar, a, **query) == {"1", "2"}
    assert await names(omar, a, **{"from": day[0]}) == {"0"}


async def test_search(omar: Person, a: str) -> None:
    await (await customer(a, name="Sara")).writes("Do you have 100% cotton?")
    await (await customer(a, name="Khalid")).writes("مرحبا")
    assert await names(omar, a, q="COTTON") == {"Sara"}
    assert await names(omar, a, q="kha") == {"Khalid"}
    assert await names(omar, a, q="مرحبا") == {"Khalid"}
    assert await names(omar, a, q="silk") == set()
    assert await names(omar, a, q="0% c") == {"Sara"}


async def test_pages(omar: Person, a: str) -> None:
    for number in range(52):
        await (await customer(a, name=f"C{number}")).writes("Hi", at=ago(number * HOUR))
    path = f"/workspaces/{a}/conversations"
    first = (await omar.get(path)).json()
    second = (await omar.get(path, cursor=first["next_cursor"])).json()
    listed = [chat["contact"]["name"] for chat in first["items"] + second["items"]]
    assert listed == [f"C{number}" for number in range(52)]


async def test_waiting(omar: Person, a: str) -> None:
    lina = await customer(a)
    first = ago(timedelta(minutes=12))
    await lina.writes("Hi", at=first)
    await lina.writes("Hello?")
    assert (await only_chat(omar, a))["waiting_since"] == first.isoformat().replace("+00:00", "Z")


async def test_replied(omar: Person, a: str) -> None:
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    await reply(omar, a, chat["id"])
    assert (await only_chat(omar, a))["waiting_since"] is None


async def test_reply_that_failed_doesnt_count(omar: Person, a: str) -> None:
    await (await customer(a)).writes("Hi", at=ago(HOUR))
    chat = await only_chat(omar, a)
    await leaves(await reply(omar, a, chat["id"], "fail"))
    assert (await only_chat(omar, a))["waiting_since"] == chat["waiting_since"]


async def test_marked_done(omar: Person, a: str) -> None:
    lina = await customer(a)
    await lina.writes("Thanks", at=ago(HOUR))
    chat = await only_chat(omar, a)
    done = await omar.post(f"/workspaces/{a}/conversations/{chat['id']}/waiting/done")
    assert done.json()["waiting_since"] is None
    again = ago(timedelta(minutes=1))
    await lina.writes("One more thing", at=again)
    since = (await only_chat(omar, a))["waiting_since"]
    assert since == again.isoformat().replace("+00:00", "Z")


async def test_note_only(omar: Person, a: str) -> None:
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    await omar.post(f"/workspaces/{a}/conversations/{chat['id']}/notes", {"text": "VIP"})
    assert (await only_chat(omar, a))["waiting_since"] == chat["waiting_since"]


async def test_converted(omar: Person, a: str, b: str, session: AsyncSession) -> None:
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    path = f"/workspaces/{a}/conversations/{chat['id']}/converted"
    day = (ago(DAY), ago(-HOUR))
    for _ in range(2):
        assert (await omar.put(path, {"converted": True})).json()["converted"] is True
    assert await count_conversions(session, UUID(a), *day) == 1
    assert await count_conversions(session, UUID(b), *day) == 0
    assert (await omar.put(path, {"converted": False})).json()["converted"] is False
    assert await count_conversions(session, UUID(a), *day) == 0


async def test_count_unread(sara: Person, omar: Person, a: str, b: str, session) -> None:
    lina = await customer(a, name="Lina")
    await lina.writes("Hi")
    await (await customer(a, name="Nora")).writes("Hi")
    assert await count_unread(session, UUID(a)) == 2
    chat = (await chats(omar, a, q="Lina"))[0]
    await sara.post(f"/workspaces/{a}/conversations/{chat['id']}/read")
    assert await count_unread(session, UUID(a)) == 1, "one person of the team is enough"
    await lina.writes("Hello?")
    assert await count_unread(session, UUID(a)) == 2
    assert await count_unread(session, UUID(b)) == 0


async def test_count_ai_replies(omar: Person, a: str, session: AsyncSession) -> None:
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    await reply(omar, a, chat["id"])
    assert await count_ai_replies(session, UUID(a), ago(DAY), ago(-HOUR)) == 0


async def test_details_and_older_messages(omar: Person, a: str) -> None:
    lina = await customer(a)
    for number in range(52):
        await lina.writes(f"{number}", at=ago(number * timedelta(minutes=1)))
    chat = await only_chat(omar, a)
    path = f"/workspaces/{a}/conversations/{chat['id']}"
    assert (await omar.get(path)).json() == chat
    first = (await omar.get(f"{path}/messages")).json()
    second = (await omar.get(f"{path}/messages", before=first["next_cursor"])).json()
    listed = [message["text"] for message in first["items"] + second["items"]]
    assert listed == [str(number) for number in range(52)]


async def test_disconnected_channel(omar: Person, a: str, session: AsyncSession) -> None:
    from app.modules.channels.models import ChannelAccount

    lina = await customer(a, "instagram")
    await lina.writes("Hi")
    assert (await only_chat(omar, a))["channel_status"] == "connected"
    account = await session.get_one(ChannelAccount, lina.account.id)
    account.status = "needs_reauth"
    await session.commit()
    assert (await only_chat(omar, a))["channel_status"] == "disconnected"


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "", None),
        ("GET", "/messages", None),
        ("POST", "/read", None),
        ("POST", "/messages", {"type": "text", "text": "Hi", "client_id": "1"}),
        ("POST", "/notes", {"text": "Hi"}),
        ("POST", "/typing", None),
        ("POST", "/waiting/done", None),
        ("PUT", "/converted", {"converted": True}),
        ("POST", "/claim", None),
        ("PUT", "/assignee", {"member_id": str(uuid4())}),
        ("DELETE", "/assignee", None),
    ],
)
async def test_other_business(
    omar: Person, a: str, bilal: Person, b: str, method: str, path: str, body: dict | None
) -> None:
    await (await customer(b)).writes("Hi")
    theirs = await only_chat(bilal, b)
    before = await messages(bilal, b, theirs["id"])
    response = await omar.call(
        method, f"/workspaces/{a}/conversations/{theirs['id']}{path}", json=body
    )
    assert response.status_code == 404
    assert await chats(omar, a) == []
    assert await only_chat(bilal, b) == theirs
    assert await messages(bilal, b, theirs["id"]) == before
