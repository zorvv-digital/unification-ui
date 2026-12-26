"""When the AI doesn't answer: outside its hours, handed over, or down."""

from datetime import UTC, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai import jobs
from app.modules.ai.hours import DAYS
from app.modules.ai.models import Handover
from app.modules.inbox.jobs import send_message
from app.modules.inbox.models import Conversation
from app.modules.plans.models import UsageEvent
from app.ports.llm import LlmError
from tests.ai import PlannedAi, change_controls, planned, said, think, turn_on
from tests.chats import DAY, HOUR, ago, chats, customer, leaves, messages, only_chat, reply, sent
from tests.helpers import eventually
from tests.people import Person

DUBAI = ZoneInfo("Asia/Dubai")
CANT_REPLY = "AI couldn't reply. Please reply to the customer."


def hours(start: timedelta, end: timedelta) -> dict:
    """Active every day, from and to so much away from now."""
    now = datetime.now(DUBAI)
    one = {
        "days": list(DAYS),
        "start": f"{now + start:%H:%M}",
        "end": f"{now + end:%H:%M}",
    }
    return {"hours_enabled": True, "hours": [one]}


async def fails(message_id: str) -> None:
    """The last try failed too."""
    await jobs._reply_failed(message_id)


# Active hours


async def test_inside(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a, **hours(-HOUR, HOUR))
    await (await customer(a)).writes("Hi")
    ai.will("Hello")
    await think()
    assert await said(omar, a, (await only_chat(omar, a))["id"]) == ["Hello"]


async def test_outside(omar: Person, a: str, ai: PlannedAi, session: AsyncSession) -> None:
    """One away message that names when it is back."""
    away = hours(2 * HOUR, 3 * HOUR)
    clock = datetime.strptime(away["hours"][0]["start"], "%H:%M")
    back = f"{clock.hour}:{clock:%M}"
    await turn_on(a, **away)
    lina = await customer(a)
    await lina.writes("Hi")
    await think()
    chat = await only_chat(omar, a)
    expected = f"Hi! I'm the AI assistant. I can reply again at {back}."
    assert await said(omar, a, chat["id"], "system") == [expected]
    assert chat["ai"]["reason_text"] == (
        f"AI is outside its active hours. It replies again at {back}."
    )
    assert chat["ai"]["effective"] is True
    assert chat["waiting_since"]  # it is no answer
    [message, _] = await messages(omar, a, chat["id"])
    await send_message(message["id"])
    assert sent()[-1][2].text == expected
    assert ai.inputs == []
    assert await session.scalar(select(func.count(UsageEvent.id))) == 0


async def test_second_message(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a, **hours(2 * HOUR, 3 * HOUR))
    lina = await customer(a)
    for words in ("Hi", "Hello?"):
        await lina.writes(words)
        await think()
    chat = await only_chat(omar, a)
    assert len(await said(omar, a, chat["id"], "system")) == 1
    assert chat["ai"]["reason_text"].startswith("AI is outside its active hours.")


async def test_every_customer_gets_an_away_message(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a, **hours(2 * HOUR, 3 * HOUR))
    for name in ("Sara", "Lina"):
        await (await customer(a, name=name)).writes("Hi")
    await think()
    for chat in await chats(omar, a):
        assert len(await said(omar, a, chat["id"], "system")) == 1


async def test_next_period(omar: Person, a: str, ai: PlannedAi, session: AsyncSession) -> None:
    """The AI was active in between: the next time outside, the customer is told again."""
    await turn_on(a, **hours(-2 * HOUR, -HOUR))
    lina = await customer(a)
    await lina.writes("Hi")
    await think()
    await session.execute(update(Conversation).values(away_sent_at=ago(3 * HOUR)))
    await session.commit()
    await lina.writes("Hi again")
    await think()
    chat = await only_chat(omar, a)
    assert len(await said(omar, a, chat["id"], "system")) == 2


async def test_doesnt_say_ai(omar: Person, a: str, ai: PlannedAi) -> None:
    away = hours(2 * HOUR, 3 * HOUR)
    await turn_on(a, away_says_ai=False, away_text="We're back at {time}.", **away)
    await (await customer(a)).writes("Hi")
    await think()
    [away_text] = await said(omar, a, (await only_chat(omar, a))["id"], "system")
    assert away_text.startswith("Hi! We're back at ")
    assert "AI" not in away_text


async def test_nobody_is_told_when_a_person_answered(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a, **hours(2 * HOUR, 3 * HOUR))
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    await reply(omar, a, chat["id"], "Hello!")
    await think()
    assert await said(omar, a, chat["id"], "system") == []


# Handover


async def test_asks_for_a_person(
    omar: Person, a: str, ai: PlannedAi, alerts: list, session: AsyncSession
) -> None:
    await turn_on(a)
    await (await customer(a)).writes("can I talk to someone?")
    told = {"reason": "asked_for_person", "message": "Wants to talk to someone."}
    ai.will("Our team will reply here soon.", calls=[("handover", told)])
    await think()
    chat = await only_chat(omar, a)
    at = chat["ai"]["handover"].pop("at")
    assert at
    assert chat["ai"]["handover"] == told | {"reason_text": "asked for a person"}
    assert chat["ai"]["effective"] is True  # it doesn't switch the AI off
    assert await said(omar, a, chat["id"]) == ["Our team will reply here soon."]
    [(workspace_id, kind, details)] = alerts
    assert (str(workspace_id), kind) == (a, "handover")
    assert details == {"conversation_id": chat["id"], "reason": "asked_for_person"}


async def test_says_hi_two_days_later(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    lina = await customer(a)
    await lina.writes("I want to buy it")
    told = {"reason": "ready_to_buy", "message": "Wants the blue phone."}
    ai.will("Our team will reply soon.", calls=[("handover", told)])
    await think()
    await lina.writes("hi")
    ai.will("Hi! Our team will reply soon.")
    await think()
    assert "Wants the blue phone." in ai.inputs[-1].prompt
    chat = await only_chat(omar, a)
    assert (await said(omar, a, chat["id"]))[-1] == "Hi! Our team will reply soon."
    assert chat["ai"]["handover"]["message"] == "Wants the blue phone."


async def test_handed_over_again(
    omar: Person, a: str, ai: PlannedAi, session: AsyncSession
) -> None:
    """One open handover per chat, with the newest reason."""
    await turn_on(a)
    lina = await customer(a)
    for reason in ("ready_to_buy", "complaint"):
        await lina.writes(reason)
        ai.will("Soon.", calls=[("handover", {"reason": reason, "message": reason})])
        await think()
    assert (await only_chat(omar, a))["ai"]["handover"]["reason"] == "complaint"
    assert await session.scalar(select(func.count(Handover.id))) == 1


# The AI provider is down


async def test_llm_down(
    omar: Person, a: str, ai: PlannedAi, session: AsyncSession, workers: None
) -> None:
    """With the real jobs: three tries, then the flag. The customer gets nothing."""
    before = len(sent())
    await turn_on(a)
    for _ in range(3):
        ai.will(error=LlmError("down"))
    await (await customer(a)).writes("Hi")

    async def flagged() -> bool:
        return (await only_chat(omar, a))["ai"]["failed"]

    await eventually(flagged)
    assert len(ai.inputs) == 3
    chat = await only_chat(omar, a)
    assert chat["ai"]["reason_text"] == CANT_REPLY
    assert chat["ai"]["effective"] is True
    assert chat["waiting_since"]
    assert len(await messages(omar, a, chat["id"])) == 1
    assert len(sent()) == before


async def test_failed_but_a_person_answered(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    [(message_id, _)] = await planned()
    chat = await only_chat(omar, a)
    await reply(omar, a, chat["id"], "Hello!")
    await fails(message_id)
    assert (await only_chat(omar, a))["ai"]["failed"] is False


async def test_failed_but_the_customer_wrote_again(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    lina = await customer(a)
    await lina.writes("Hi")
    [(message_id, _)] = await planned()
    await lina.writes("Hello?")
    await fails(message_id)
    assert (await only_chat(omar, a))["ai"]["failed"] is False


async def test_retry(omar: Person, a: str, ai: PlannedAi, session: AsyncSession) -> None:
    """7 failed, one answered by a person: 6, at the speed that the business may use."""
    await turn_on(a, retry_per_minute=2)
    names = ["Sara", "Lina", "Omar", "Noor", "Adam", "Huda", "Zaid"]
    for name in names:
        await (await customer(a, name=name)).writes(f"I am {name}")
    for message_id, _ in await planned():
        await fails(message_id)
    await session.execute(text("DELETE FROM procrastinate_jobs WHERE status = 'todo'"))
    await session.commit()
    assert await jobs.count_failed(session, UUID(a)) == 7
    everyone = await chats(omar, a)
    await leaves(await reply(omar, a, everyone[0]["id"], "Hello!"))
    assert await jobs.count_failed(session, UUID(a)) == 6

    started = datetime.now(UTC)
    await jobs.retry_failed(a)
    await jobs.retry_failed(a)  # pressed twice
    times = [at for _, at in await planned()]
    assert len(times) == 6
    assert [round((at - times[0]).total_seconds()) for at in times] == [0, 30, 60, 90, 120, 150]
    assert times[0] - started < timedelta(seconds=5)
    for _ in range(6):
        ai.will("Sorry for the wait!")
    await think()
    assert await jobs.count_failed(session, UUID(a)) == 0
    assert not any(chat["ai"]["failed"] for chat in await chats(omar, a))


async def test_retry_only_this_business(a: str, b: str, session: AsyncSession) -> None:
    await turn_on(b)
    await (await customer(b)).writes("Hi")
    [(message_id, _)] = await planned()
    await fails(message_id)
    await jobs.retry_failed(a)
    assert len(await planned()) == 1  # only the first one, that the test left
    assert await jobs.count_failed(session, UUID(a)) == 0
    assert await jobs.count_failed(session, UUID(b)) == 1


async def test_retry_after_24_hours(
    omar: Person, a: str, ai: PlannedAi, session: AsyncSession
) -> None:
    """Too late for the AI: a person must still act, so it stays flagged."""
    await turn_on(a)
    await (await customer(a)).writes("Hi", at=ago(DAY + HOUR))
    [(message_id, _)] = await planned()
    await fails(message_id)
    await jobs.retry_failed(a)
    await think()
    assert ai.inputs == []
    assert (await only_chat(omar, a))["ai"]["failed"] is True


async def test_switched_off_after_a_failure(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    [(message_id, _)] = await planned()
    await fails(message_id)
    await change_controls(a, enabled=False)
    ai_shown = (await only_chat(omar, a))["ai"]
    assert ai_shown["failed"] is True
    assert ai_shown["reason_text"] == "AI is off for the whole business in Settings."


@pytest.mark.parametrize("sender", ["person", "phone"])
async def test_an_answer_ends_the_flag(omar: Person, a: str, ai: PlannedAi, sender: str) -> None:
    await turn_on(a)
    lina = await customer(a)
    await lina.writes("Hi")
    [(message_id, _)] = await planned()
    await fails(message_id)
    if sender == "person":
        await reply(omar, a, (await only_chat(omar, a))["id"], "Hello!")
    else:
        await lina.writes("Hello!", from_phone_app=True)
    assert (await only_chat(omar, a))["ai"]["failed"] is False
