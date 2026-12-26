"""The AI brings in a person."""

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.handover_reasons import WHEN, HandoverReason
from app.modules.ai.models import Handover
from app.modules.ai.prompt import fit
from app.modules.ai.tools import ToolContext, WantedHandover, ai_tool
from app.modules.inbox.models import Conversation
from app.modules.notifications.service import notify
from app.ports.agent_runtime import Tool

LONGEST_MESSAGE = 300


class HandOver(BaseModel):
    reason: HandoverReason = Field(
        description="The first that fits. "
        + " ".join(f"{reason}: {when}." for reason, when in WHEN.items())
    )
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] = Field(
        description="For the team, in English, one or two short sentences: what the customer wants,"
        " with the product, number, size and date that they gave."
    )


@ai_tool("acts")
def handover(context: ToolContext) -> Tool:
    async def run(asked: HandOver) -> str:
        context.handover = WantedHandover(asked.reason, fit(asked.message, LONGEST_MESSAGE))
        return "Done: the team is told. Now tell the customer that they will reply here soon."

    return Tool(
        "handover",
        "Brings in a person from the team. The chat stays with you for small talk until they come.",
        HandOver,
        run,
    )


async def save_handover(
    session: AsyncSession, conversation: Conversation, wanted: WantedHandover
) -> None:
    """Part of the caller's transaction. One is open already: it gets the new reason."""
    new = {"reason": wanted.reason, "message": wanted.message}
    await session.execute(
        insert(Handover)
        .values(workspace_id=conversation.workspace_id, conversation_id=conversation.id, **new)
        .on_conflict_do_update(
            index_elements=["conversation_id"], index_where=text("resolved_at IS NULL"), set_=new
        )
    )


async def tell_the_team(conversation: Conversation, wanted: WantedHandover) -> None:
    """After the commit. No customer words in it: alerts are also written to the log."""
    await notify(
        conversation.workspace_id,
        "handover",
        conversation_id=str(conversation.id),
        reason=wanted.reason,
    )
