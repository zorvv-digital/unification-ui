from typing import get_args

import pytest

from app.modules.ai.handover_reasons import REASONS, SHOWN, WHEN, HandoverReason
from app.modules.ai.tools import ToolContext, WantedHandover, tools_for
from tests.ai import use_tool

WID = "00000000-0000-0000-0000-000000000001"


@pytest.mark.parametrize("arguments", [{}, {"message": ""}, {"message": "  "}], ids=str)
async def test_missing_message(arguments: dict) -> None:
    result, context = await use_tool(WID, "handover", reason="complaint", **arguments)
    assert "Wrong arguments: message" in result
    assert context.handover is None


async def test_unknown_reason() -> None:
    result, context = await use_tool(WID, "handover", reason="bored", message="x")
    assert "Wrong arguments: reason" in result
    assert context.handover is None


@pytest.mark.parametrize("reason", REASONS)
async def test_every_reason(reason: HandoverReason) -> None:
    _, context = await use_tool(WID, "handover", reason=reason, message=" Wants 2 iPhones. ")
    assert context.handover == WantedHandover(reason, "Wants 2 iPhones.")


async def test_long_message_is_cut() -> None:
    _, context = await use_tool(WID, "handover", reason="other", message="Wants it. " * 50)
    assert len(context.handover.message) <= 300


def test_every_reason_is_explained() -> None:
    assert set(WHEN) == set(SHOWN) == set(get_args(HandoverReason))


def test_a_draft_only_reads() -> None:
    names = {tool.name for tool in tools_for(ToolContext(WID, "Asia/Dubai"), only_reading=True)}
    assert names == {"search_products", "find_offers", "read_instruction"}
