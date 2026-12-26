"""Scenarios: playground/test-chat."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.models import Handover
from app.modules.inbox.models import Message
from app.modules.plans.models import UsageEvent
from app.modules.playground.versions import add_version, lock_agent
from app.ports.llm import LlmError
from tests.ai import PlannedAi, change_controls, remove_agent
from tests.chats import sent
from tests.people import Person, add_member

PDF = b"%PDF-1.7 prices"


async def ask(who: Person, wid: str, text: str = "How much is it?"):
    return await who.post(f"/workspaces/{wid}/playground/messages", {"text": text})


async def answer_of(who: Person, wid: str, text: str = "How much is it?") -> dict:
    answer = await ask(who, wid, text)
    assert answer.status_code == 200, answer.text
    return answer.json()


async def chat(who: Person, wid: str) -> list[dict]:
    """Oldest first."""
    answer = await who.get(f"/workspaces/{wid}/playground/messages")
    assert answer.status_code == 200, answer.text
    return answer.json()["items"][::-1]


async def test_reply(omar: Person, a: str, ai: PlannedAi, session: AsyncSession) -> None:
    ai.will("AED 100.", "Is it for you?")
    reply = await answer_of(omar, a)
    assert (reply["role"], reply["texts"]) == ("agent", ["AED 100.", "Is it for you?"])
    assert (reply["files"], reply["handover"]) == ([], None)
    assert reply["version"]["number"] == 1
    [question, answer] = await chat(omar, a)
    assert (question["role"], question["texts"]) == ("customer", ["How much is it?"])
    assert question["version"] is None
    assert answer == reply

    # The agent has its live prompt and all its tools, and remembers the chat.
    ai.will("Yes.")
    await answer_of(omar, a, "In blue?")
    first, second = ai.inputs
    assert "Your name is Noor. You work for A " in first.prompt
    assert {"search_products", "send_file", "handover"} <= {tool.name for tool in first.tools}
    assert [
        (m.role, m.text.splitlines()[1] if m.role == "user" else m.text) for m in second.messages
    ] == [
        ("user", "How much is it?"),
        ("assistant", "AED 100."),
        ("assistant", "Is it for you?"),
        ("user", "In blue?"),
    ]
    events = (await session.scalars(select(UsageEvent))).all()
    assert [(e.kind, e.tokens_in, str(e.workspace_id)) for e in events] == [
        ("playground", 100, a)
    ] * 2


async def test_the_next_reply_uses_the_new_version(
    omar: Person, a: str, ai: PlannedAi, session: AsyncSession
) -> None:
    ai.will("Hello! Thank you so much for…")
    assert (await answer_of(omar, a))["version"]["number"] == 1
    agent = await lock_agent(session, UUID(a))
    await add_version(session, agent, agent.sections | {"style": "Be short."}, "Short", omar.id)
    await session.commit()
    ai.will("AED 100.")
    assert (await answer_of(omar, a))["version"]["number"] == 2
    assert "Be short." in ai.inputs[1].prompt
    assert [m["version"] and m["version"]["number"] for m in await chat(omar, a)] == [
        *(None, 1),
        *(None, 2),
    ]


async def test_ai_is_off(omar: Person, a: str, ai: PlannedAi) -> None:
    """Also outside the active hours."""
    closed = [{"days": ["mon"], "start": "03:00", "end": "03:01"}]
    await change_controls(a, enabled=False, hours_enabled=True, hours=closed)
    ai.will("I'm here.")
    assert (await answer_of(omar, a))["texts"] == ["I'm here."]


async def test_file(omar: Person, a: str, ai: PlannedAi, session: AsyncSession) -> None:
    files = {"file": ("Prices.pdf", PDF)}
    file = (await omar.post(f"/workspaces/{a}/files", files=files)).json()
    left = len(sent())
    ai.will("Here it is.", calls=[("send_file", {"file_id": file["id"]})])
    reply = await answer_of(omar, a, "Your price list?")
    [card] = reply["files"]
    assert (card["name"], card["mime"]) == ("Prices.pdf", "application/pdf")
    opened = await omar.client.get(card["url"])
    assert opened.content == PDF
    # Nothing sent: no message exists, and none left.
    assert await session.scalar(select(func.count(Message.id))) == 0
    assert len(sent()) == left
    ai.will("Yes.")
    await answer_of(omar, a, "Thanks")
    assert ("assistant", "[File]") in [(m.role, m.text) for m in ai.inputs[1].messages]


async def test_handover(
    omar: Person, a: str, ai: PlannedAi, alerts: list, session: AsyncSession
) -> None:
    wanted = {"reason": "ready_to_buy", "message": "Wants 2 iPhones today."}
    ai.will("Our team will reply here soon.", calls=[("handover", wanted)])
    reply = await answer_of(omar, a, "I want 2")
    assert reply["handover"] == wanted | {"reason_text": "ready to buy"}
    assert alerts == []
    assert await session.scalar(select(func.count(Handover.id))) == 0
    # From now on the agent knows it, like in a real chat. "New chat" ends it.
    for _ in range(2):
        ai.will("They will reply soon.")
    await answer_of(omar, a, "And?")
    assert "already handed over to the team (ready to buy)" in ai.inputs[1].prompt
    assert (await omar.delete(f"/workspaces/{a}/playground/messages")).status_code == 204
    await answer_of(omar, a, "Hi")
    assert "already handed over" not in ai.inputs[2].prompt


async def test_new_chat(omar: Person, people, a: str, ai: PlannedAi) -> None:
    """V1: everyone has their own."""
    lina = people("Lina")
    await add_member(a, lina, ["agent.edit"])
    for who in (omar, lina):
        ai.will(f"Hi {who.identity.name}")
        await answer_of(who, a, "Hi")
    assert [m["texts"] for m in await chat(omar, a)] == [["Hi"], ["Hi Omar"]]
    assert len(ai.inputs[1].messages) == 1
    await omar.delete(f"/workspaces/{a}/playground/messages")
    assert await chat(omar, a) == []
    assert [m["texts"] for m in await chat(lina, a)] == [["Hi"], ["Hi Lina"]]


async def test_agent_failed(omar: Person, a: str, ai: PlannedAi, session: AsyncSession) -> None:
    ai.will(error=LlmError("down"))
    answer = await ask(omar, a)
    assert (answer.status_code, answer.json()["error"]) == (502, "agent_failed")
    assert answer.json()["message"] == "The AI couldn't answer. Try again."
    assert await chat(omar, a) == []
    assert await session.scalar(select(func.count(UsageEvent.id))) == 0


async def test_nothing_to_ask(omar: Person, a: str, ai: PlannedAi) -> None:
    for text in (" ", "x" * 4097):
        assert (await ask(omar, a, text)).status_code == 422
    await remove_agent(a)
    assert (await ask(omar, a)).json()["error"] == "agent_not_ready"
    assert ai.inputs == []


async def test_no_permission(sara: Person, a: str, ai: PlannedAi) -> None:
    path = f"/workspaces/{a}/playground/messages"
    for answer in (await sara.get(path), await ask(sara, a), await sara.delete(path)):
        assert (answer.status_code, answer.json()["permission"]) == (403, "agent.edit")
    assert ai.inputs == []


async def test_other_business(omar: Person, a: str, bilal: Person, b: str, ai: PlannedAi) -> None:
    ai.will("Hello from B")
    await answer_of(bilal, b)
    path = f"/workspaces/{b}/playground/messages"
    for answer in (await omar.get(path), await ask(omar, b), await omar.delete(path)):
        assert answer.status_code == 404
    assert await chat(omar, a) == []
    assert len(await chat(bilal, b)) == 2
