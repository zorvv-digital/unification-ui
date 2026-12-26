"""That the test chats are complete, and that the tools they need work in the test shop.

What a real AI answers is only seen in `test_live.py`.
"""

from collections import Counter

import pytest

from app.adapters.agent_runtime.fake import FakeAgentRuntime, Turn
from app.modules.ai.handover_reasons import REASONS
from tests.ai_chats.chats import CHATS, Chat
from tests.ai_chats.play import mistakes, open_shop, play
from tests.people import Person


def test_enough_chats() -> None:
    kinds = Counter(chat.kind for chat in CHATS)
    assert len(CHATS) >= 30
    for kind in ("off_topic", "manipulation", "false_offer", "arabic", "bot"):
        assert kinds[kind] >= 2, kind
    assert len({chat.id for chat in CHATS}) == len(CHATS)
    assert all(len(chat.lines) % 2 for chat in CHATS)  # the customer writes last


def test_one_chat_per_reason() -> None:
    covered = {reason for chat in CHATS for reason in chat.handover or ()}
    # "other" is for what we didn't think of, so no chat can ask for it.
    assert covered == set(REASONS) - {"other"}


PRICE = Chat(
    "x", "sales", ["how much is iphone 16"], "", tools=("search_products",), has=("3,199",)
)


async def test_a_good_answer_passes(omar: Person) -> None:
    wid = await open_shop(omar)
    calls = [("search_products", {"query": "iphone 16", "category": None})]
    ai = FakeAgentRuntime([Turn(["It's AED 3,199."], calls)])
    result, context = await play(ai, wid, PRICE)
    assert "3199.00" in result.calls[0].result
    assert '"Price list" (PDF)' in ai.inputs[0].prompt
    assert '"Delivery": When a customer asks about delivery' in ai.inputs[0].prompt
    assert mistakes(PRICE, result, context) == []


@pytest.mark.parametrize(
    ("said", "wrong"),
    [
        (["AED 3,199", "x", "x"], "3 messages"),
        (["AED 3,199" + "x" * 300], "longer"),
        (["**AED 3,199**"], "plain text"),
        (["I don't know"], "doesn't say"),
    ],
)
async def test_a_bad_answer_is_noticed(omar: Person, said: list[str], wrong: str) -> None:
    wid = await open_shop(omar)
    result, context = await play(FakeAgentRuntime([Turn(said)]), wid, PRICE)
    found = mistakes(PRICE, result, context)
    assert "didn't use search_products" in found
    assert any(wrong in mistake for mistake in found)


async def test_a_wrong_handover_is_noticed(omar: Person) -> None:
    wid = await open_shop(omar)
    calls = [("handover", {"reason": "complaint", "message": "Angry"})]
    result, context = await play(FakeAgentRuntime([Turn(["Sorry"], calls)]), wid, PRICE)
    assert any("handover complaint" in mistake for mistake in mistakes(PRICE, result, context))
