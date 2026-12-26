"""Scenarios of ai-controls and handover for the calls that people make."""

import asyncio
from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai import service
from app.modules.ai.jobs import _reply_failed, count_failed
from app.modules.ai.models import AiSettings
from app.modules.channels.models import ChannelAccount
from app.modules.plans.models import UsageEvent
from app.ports.llm import LlmError
from tests.ai import PlannedAi, make_agent, planned, remove_agent, said, think, turn_on
from tests.chats import DAY, HOUR, ago, chats, customer, messages, only_chat, sent
from tests.helpers import eventually
from tests.people import Person, add_member
from tests.realtime.test_events import next_event, open_stream

MORNING = {"days": ["mon", "tue"], "start": "09:00", "end": "18:00"}
NEW = {
    "enabled": False,
    "platforms": {"whatsapp": True, "instagram": True, "messenger": True},
    "delay_min_s": 5,
    "delay_max_s": 10,
    "human_first_s": 60,
    "hours_enabled": False,
    "hours": [],
    "away_text": "I can reply again at {time}.",
    "away_says_ai": True,
}


async def controls(who: Person, wid: str) -> dict:
    response = await who.get(f"/workspaces/{wid}/ai-controls")
    assert response.status_code == 200, response.text
    return response.json()


async def change(who: Person, wid: str, **values):
    return await who.patch(f"/workspaces/{wid}/ai-controls", values)


async def switch(who: Person, wid: str, chat_id: str, enabled: bool):
    return await who.put(f"/workspaces/{wid}/conversations/{chat_id}/ai", {"enabled": enabled})


# Settings


async def test_new_business(omar: Person, sara: Person, a: str) -> None:
    assert await controls(omar, a) == NEW
    assert await controls(sara, a) == NEW
    await (await customer(a)).writes("Hi")
    assert (await only_chat(omar, a))["ai"]["chat_switch"] is True


async def test_change(omar: Person, a: str) -> None:
    """Only what was sent changes; the next call shows it."""
    await make_agent(a)
    new = {"enabled": True, "delay_min_s": 0, "delay_max_s": 0, "away_says_ai": False}
    answer = await change(omar, a, **new)
    assert answer.status_code == 200, answer.text
    assert answer.json() == NEW | new
    answer = await change(omar, a, hours_enabled=True, hours=[MORNING], away_text=" Back soon. ")
    assert answer.json() == NEW | new | {
        "hours_enabled": True,
        "hours": [MORNING],
        "away_text": "Back soon.",
    }
    assert await controls(omar, a) == answer.json()


@pytest.mark.parametrize(
    ("values", "field", "message"),
    [
        ({"delay_min_s": 11}, "delay_max_s", "This can't be shorter than the first number."),
        ({"delay_max_s": 4}, "delay_max_s", "This can't be shorter than the first number."),
        (
            {"hours_enabled": True},
            "hours",
            "Add at least one time range, or turn active hours off.",
        ),
        ({"delay_min_s": -1}, "delay_min_s", None),
        ({"human_first_s": 3601}, "human_first_s", None),
        ({"human_first_s": None}, "human_first_s", None),
        ({"away_text": " "}, "away_text", None),
        ({"away_text": "x" * 301}, "away_text", None),
        ({"hours": [MORNING | {"days": []}]}, "hours.0.days", None),
        ({"hours": [MORNING | {"start": "25:00"}]}, "hours.0.start", None),
    ],
    ids=str,
)
async def test_wrong_settings(
    omar: Person, a: str, values: dict, field: str, message: str | None
) -> None:
    answer = await change(omar, a, **values)
    assert answer.status_code == 422, answer.text
    assert field in answer.json()["fields"]
    assert message is None or answer.json()["message"] == message
    assert await controls(omar, a) == NEW


async def test_turn_on_without_an_agent(omar: Person, a: str) -> None:
    await remove_agent(a)
    answer = await change(omar, a, enabled=True)
    assert (answer.status_code, answer.json()["error"]) == (409, "agent_not_ready")
    assert answer.json()["message"] == "Set up your agent in the Playground first."
    assert await controls(omar, a) == NEW
    assert (await change(omar, a, enabled=False, delay_max_s=20)).status_code == 200


async def test_platform_switch(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    path = f"/workspaces/{a}/ai-controls/platforms"
    answer = await omar.put(f"{path}/whatsapp", {"enabled": False})
    assert answer.json()["platforms"] == NEW["platforms"] | {"whatsapp": False}
    await omar.put(f"{path}/whatsapp", {"enabled": False})  # two people click at once
    await (await customer(a)).writes("Hi")
    await (await customer(a, "instagram")).writes("Hi")
    ai.will("Hello from Instagram")
    await think()
    for chat in await chats(omar, a):
        expected = ["Hello from Instagram"] if chat["channel"] == "instagram" else []
        assert await said(omar, a, chat["id"]) == expected
    answer = await omar.put(f"{path}/whatsapp", {"enabled": True})
    assert answer.json()["platforms"] == NEW["platforms"]
    assert (await omar.put(f"{path}/telegram", {"enabled": True})).status_code == 422


async def test_only_the_admin_changes_settings(sara: Person, a: str) -> None:
    whatsapp = f"/workspaces/{a}/ai-controls/platforms/whatsapp"
    for answer in (
        await change(sara, a, delay_max_s=20),
        await sara.put(whatsapp, {"enabled": False}),
        await sara.get(f"/workspaces/{a}/ai-failures"),
        await sara.post(f"/workspaces/{a}/ai-failures/retry"),
    ):
        assert answer.status_code == 403
    assert await controls(sara, a) == NEW


async def test_other_business(omar: Person, a: str, b: str, bilal: Person) -> None:
    await make_agent(b)
    assert (await change(omar, b, enabled=True)).status_code == 404
    path = f"/workspaces/{b}/ai-controls/platforms/whatsapp"
    assert (await omar.put(path, {"enabled": False})).status_code == 404
    assert await controls(bilal, b) == NEW


async def test_open_screens_see_a_change(server: str, omar: Person, a: str) -> None:
    async with open_stream(server, omar, UUID(a)) as lines:
        await change(omar, a, delay_max_s=20)
        assert await next_event(lines) == ("event: ai_controls.updated", "data: {}")


# The switch of a chat


async def test_higher_switch_off(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a, enabled=False)
    await (await customer(a)).writes("Hi")
    await think()
    assert ai.inputs == []
    shown = (await only_chat(omar, a))["ai"]
    assert (shown["chat_switch"], shown["effective"]) == (True, False)
    assert shown["reason_text"] == "AI is off for the whole business in Settings."


async def test_back_on(omar: Person, a: str) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    answer = await switch(omar, a, chat["id"], False)
    assert answer.json()["ai"]["reason_text"] == "AI is off in this chat."
    for enabled in (False, True):
        await change(omar, a, enabled=enabled)
    shown = (await only_chat(omar, a))["ai"]
    assert (shown["chat_switch"], shown["effective"]) == (False, False)


async def test_unassigned_chat(omar: Person, sara: Person, a: str) -> None:
    """Also "Not claimed" of the inbox."""
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    answer = await switch(sara, a, chat["id"], False)
    assert (answer.status_code, answer.json()["error"]) == (409, "claim_required")
    assert answer.json()["message"] == "Claim this chat to change AI."
    assert (await only_chat(omar, a))["ai"]["chat_switch"] is True
    await sara.post(f"/workspaces/{a}/conversations/{chat['id']}/claim")
    assert (await switch(sara, a, chat["id"], False)).json()["ai"]["chat_switch"] is False


async def test_admin(omar: Person, a: str) -> None:
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    answer = await switch(omar, a, chat["id"], False)
    assert answer.status_code == 200
    assert (answer.json()["ai"]["chat_switch"], answer.json()["assigned_to"]) == (False, None)


async def test_not_the_assignee(omar: Person, sara: Person, a: str, people) -> None:
    lina = people("Lina")
    await add_member(a, lina)
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    await sara.post(f"/workspaces/{a}/conversations/{chat['id']}/claim")
    answer = await switch(lina, a, chat["id"], False)
    assert (answer.status_code, answer.json()["error"]) == (403, "forbidden")
    assert answer.json()["message"] == "Only Sara or an admin can change AI here."
    assert (await switch(omar, a, chat["id"], False)).status_code == 200


# Filters of the chat list


async def test_in_the_list(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    await (await customer(a)).writes("I take it")
    ai.will("Soon.", calls=[("handover", {"reason": "ready_to_buy", "message": "Wants one."})])
    await think()
    [row] = await chats(omar, a)
    assert row["ai"]["handover"]["reason_text"] == "ready to buy"


async def test_filters(omar: Person, a: str, ai: PlannedAi, session: AsyncSession) -> None:
    await turn_on(a)
    told = {"reason": "ready_to_buy", "message": "Wants two."}
    for name in ("Handed over", "Switched off", "Normal"):
        await (await customer(a, name=name)).writes("Hi")
        ai.will("Hello", calls=[("handover", told)] if name == "Handed over" else [])
        await think()
    await (await customer(a, "instagram", name="Disconnected")).writes("Hi")
    await session.execute(
        update(ChannelAccount)
        .where(ChannelAccount.type == "instagram")
        .values(status="needs_reauth")
    )
    await session.commit()

    async def names(**query) -> set[str]:
        return {chat["contact"]["name"] for chat in await chats(omar, a, **query)}

    [off] = [c for c in await chats(omar, a) if c["contact"]["name"] == "Switched off"]
    await switch(omar, a, off["id"], False)
    assert await names(handed_over=True) == {"Handed over"}
    assert await names(ai="on") == {"Handed over", "Normal"}
    assert await names(ai="off") == {"Switched off", "Disconnected"}
    for value in ("on", "off"):
        shown = {chat["ai"]["effective"] for chat in await chats(omar, a, ai=value)}
        assert shown == {value == "on"}
    await change(omar, a, enabled=False)
    assert await names(ai="on") == set()
    assert len(await names(ai="off")) == 4


# Handover


async def test_resolved(omar: Person, sara: Person, a: str, ai: PlannedAi, session) -> None:
    await turn_on(a)
    lina = await customer(a)
    await lina.writes("I want to buy it")
    told = {"reason": "ready_to_buy", "message": "Wants the blue phone."}
    ai.will("Our team will reply soon.", calls=[("handover", told)])
    await think()
    chat = await only_chat(omar, a)
    now = datetime.now(UTC)
    assert await service.count_open_handovers(session, UUID(a)) == 1
    resolve = f"/workspaces/{a}/conversations/{chat['id']}/handover/resolve"
    for _ in range(2):  # a second click changes nothing
        answer = await sara.post(resolve)
        assert answer.status_code == 200, answer.text
        assert answer.json()["ai"]["handover"] is None
    assert answer.json()["ai"]["effective"] is True
    assert await service.count_open_handovers(session, UUID(a)) == 0
    assert await service.count_handovers(session, UUID(a), now - HOUR, now + HOUR) == 1
    assert await service.count_handovers(session, UUID(a), now + HOUR, now + DAY) == 0
    who = await session.scalar(text("SELECT resolved_by FROM handovers"))
    assert who == sara.id

    await lina.writes("Thanks")
    ai.will("You're welcome!")
    await think()
    assert "Wants the blue phone." not in ai.inputs[-1].prompt
    assert (await said(omar, a, chat["id"]))[-1] == "You're welcome!"


async def test_resolve_leaves_the_switches(omar: Person, a: str) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    await switch(omar, a, chat["id"], False)
    path = f"/workspaces/{a}/conversations/{chat['id']}/handover/resolve"
    assert (await omar.post(path)).json()["ai"]["chat_switch"] is False


# "Reply with AI"


async def draft(who: Person, wid: str, chat_id: str):
    return await who.post(f"/workspaces/{wid}/conversations/{chat_id}/ai-draft")


async def test_draft(
    omar: Person, sara: Person, a: str, ai: PlannedAi, session: AsyncSession
) -> None:
    """Also while the automatic AI is off. Nothing leaves, nothing in the chat changes."""
    before = len(sent())
    await turn_on(a, enabled=False)
    await (await customer(a)).writes("Is it blue?")
    chat = await only_chat(omar, a)
    ai.will("Yes, it is blue.", "Shall I keep one for you?")
    answer = await draft(sara, a, chat["id"])
    assert answer.status_code == 200, answer.text
    assert answer.json() == {"text": "Yes, it is blue.\nShall I keep one for you?"}
    assert len(await messages(omar, a, chat["id"])) == 1
    assert await only_chat(omar, a) == chat
    assert len(sent()) == before
    names = {tool.name for tool in ai.inputs[0].tools}
    assert "search_products" in names
    assert not names & {"handover", "send_file", "send_product_image"}
    [event] = await session.scalars(select(UsageEvent))
    assert (event.kind, event.model, event.tokens_in) == ("reply_draft", "fake/test-ai", 100)


async def test_draft_fails(omar: Person, a: str, ai: PlannedAi, session: AsyncSession) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    ai.will(error=LlmError("down"))
    answer = await draft(omar, a, chat["id"])
    assert (answer.status_code, answer.json()["error"]) == (502, "draft_failed")
    assert answer.json()["message"] == "Couldn't write a draft. Try again."
    assert (await only_chat(omar, a))["ai"]["failed"] is False
    assert await session.scalar(select(func.count(UsageEvent.id))) == 0


async def test_draft_not_possible(
    omar: Person, a: str, people, ai: PlannedAi, session: AsyncSession
) -> None:
    await (await customer(a, "instagram")).writes("Hi")
    chat = await only_chat(omar, a)
    await remove_agent(a)
    assert (await draft(omar, a, chat["id"])).json()["error"] == "agent_not_ready"
    await make_agent(a)

    reader = people("Lina")
    await add_member(a, reader, ["chats.view_history"])
    assert (await draft(reader, a, chat["id"])).status_code == 403

    # Instagram, day 2: a person may write, whether a draft counts as theirs isn't decided.
    await session.execute(
        text("UPDATE conversations SET last_inbound_at = :at"), {"at": ago(2 * DAY)}
    )
    await session.commit()
    answer = await draft(omar, a, chat["id"])
    assert (answer.status_code, answer.json()["error"]) == (409, "window_closed")
    assert ai.inputs == []


# Chats that the AI couldn't answer


async def test_failures_and_retry(omar: Person, a: str, ai: PlannedAi, workers: None) -> None:
    await turn_on(a, enabled=True, human_first_s=3600)
    failures = f"/workspaces/{a}/ai-failures"
    assert (await omar.get(failures)).json() == {"count": 0}
    assert (await omar.post(f"{failures}/retry")).json() == {"count": 0}
    for name in ("Sara", "Lina"):
        await (await customer(a, name=name)).writes("Hi")
    for message_id, _ in await planned():
        await _reply_failed(message_id)
    assert (await omar.get(failures)).json() == {"count": 2}
    for _ in range(2):
        ai.will("Sorry for the wait!")
    answer = await omar.post(f"{failures}/retry")
    assert (answer.status_code, answer.json()) == (202, {"count": 2})

    async def one_is_answered() -> bool:  # the second one comes 6 seconds later
        return (await omar.get(failures)).json() == {"count": 1}

    await eventually(one_is_answered)


async def test_a_deleted_contact_doesnt_count(omar: Person, a: str, session: AsyncSession) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    [(message_id, _)] = await planned()
    await _reply_failed(message_id)
    assert await count_failed(session, UUID(a)) == 1
    contact_id = (await only_chat(omar, a))["contact"]["id"]
    assert (await omar.delete(f"/workspaces/{a}/contacts/{contact_id}")).is_success
    assert await count_failed(session, UUID(a)) == 0


async def test_first_changes_at_the_same_time(omar: Person, a: str, session: AsyncSession) -> None:
    answers = await asyncio.gather(
        change(omar, a, delay_min_s=1), change(omar, a, human_first_s=30)
    )
    assert [answer.status_code for answer in answers] == [200, 200]
    settings = await session.scalar(select(AiSettings))
    assert (settings.delay_min_s, settings.human_first_s) == (1, 30)
