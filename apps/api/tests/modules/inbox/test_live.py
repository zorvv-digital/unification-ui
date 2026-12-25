"""Scenarios: live updates of the inbox (task 4.3)."""

import asyncio
from uuid import UUID

from tests.chats import DAY, ago, customer, only_chat, reply
from tests.people import Person, add_member
from tests.realtime.test_events import next_event, open_stream


async def test_receives(server: str, omar: Person, a: str) -> None:
    lina = await customer(a)
    async with open_stream(server, omar, UUID(a)) as lines:
        await lina.writes("Hi")
        chat = await only_chat(omar, a)
        type, data = await next_event(lines)
        assert type == "event: message.created"
        assert chat["id"] in data
        assert "Hi" not in data, "ids only"
        assert (await next_event(lines))[0] == "event: conversation.updated"
        await reply(omar, a, chat["id"])
        assert (await next_event(lines))[0] == "event: message.created"


async def test_old_chats_hidden(server: str, omar: Person, a: str, people) -> None:
    old = await customer(a, name="Old")
    await old.writes("Hi", at=ago(DAY))
    lina = people("Lina")
    await add_member(a, lina, ["chats.reply"])
    async with open_stream(server, lina, UUID(a)) as lines:
        await old.writes("Again")
        await (await customer(a, name="New")).writes("Hi")
        new = await only_chat(lina, a)
        # The first event that arrives is the one of the chat they may see.
        assert new["id"] in (await next_event(lines))[1]


async def test_other_business(server: str, omar: Person, a: str, bilal: Person, b: str) -> None:
    async with open_stream(server, omar, UUID(a)) as lines:
        await (await customer(b)).writes("Hi")
        await (await customer(a)).writes("Hi")
        assert (await only_chat(omar, a))["id"] in (await next_event(lines))[1]


async def test_removed_member_stops_receiving(
    server: str, sara: Person, omar: Person, a: str
) -> None:
    members = (await omar.get(f"/workspaces/{a}/members")).json()["members"]
    member_id = next(member["id"] for member in members if member["name"] == "Sara")
    async with open_stream(server, sara, UUID(a)) as lines, asyncio.timeout(3):
        await omar.delete(f"/workspaces/{a}/members/{member_id}")
        await (await customer(a)).writes("Hi")
        assert [line async for line in lines if line.startswith("event")] == [], "closed"
