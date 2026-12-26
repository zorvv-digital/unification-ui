"""The AI in tests: `ai.will("Hello")` plans its next reply, `think()` lets it write."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select, text

from app.adapters.agent_runtime.fake import FakeAgentRuntime, Turn
from app.core.db import get_sessionmaker
from app.modules.ai.controls import defaults
from app.modules.ai.jobs import reply
from app.modules.ai.models import Agent, AiSettings
from app.modules.ai.tools import ToolContext, tools_for
from app.modules.playground.models import AgentVersion
from app.modules.tagging.classifier import classify
from tests.chats import messages
from tests.people import Person


class PlannedAi:
    def __init__(self, runtime: FakeAgentRuntime) -> None:
        self.runtime = runtime

    def will(self, *messages: str, **more: Any) -> None:
        """`calls=[(tool, arguments)]`: first uses these tools."""
        self.runtime.turns.append(Turn(list(messages), **more))

    @property
    def inputs(self) -> list:
        return self.runtime.inputs


async def make_agent(wid: str, **sections: str) -> None:
    """As if the business had set up its agent in the playground. Also after `remove_agent`."""
    async with get_sessionmaker()() as session:
        agent = await session.get(Agent, UUID(wid)) or Agent(
            workspace_id=UUID(wid),
            current_version_id=await session.scalar(
                select(AgentVersion.id).where(AgentVersion.workspace_id == UUID(wid))
            ),
        )
        agent.name = "Noor"
        agent.sections = {"role": "You are Noor, a friendly salesperson."} | sections
        session.add(agent)
        await session.commit()


async def remove_agent(wid: str) -> None:
    """Every business has one from the start; the AI must also stay quiet without it."""
    async with get_sessionmaker()() as session:
        await session.execute(delete(Agent).where(Agent.workspace_id == UUID(wid)))
        await session.commit()


async def use_tool(wid: str, name: str, /, **arguments: Any) -> tuple[str, ToolContext]:
    """What the AI of this business gets back, and what will happen when its reply leaves."""
    context = ToolContext(UUID(wid), "Asia/Dubai")
    [tool] = [tool for tool in tools_for(context) if tool.name == name]
    return await tool.call(arguments), context


async def turn_on(wid: str, **changes: Any) -> None:
    """An agent, and the business switch on. Without waiting, unless `changes` say so."""
    await (remove_agent if changes.pop("without_agent", False) else make_agent)(wid)
    fast = {"enabled": True, "delay_min_s": 0, "delay_max_s": 0, "human_first_s": 0}
    await change_controls(wid, **fast | changes)


async def change_controls(wid: str, **changes: Any) -> None:
    async with get_sessionmaker()() as session:
        settings = await session.get(AiSettings, UUID(wid)) or defaults(UUID(wid))
        for name, value in changes.items():
            setattr(settings, name, value)
        session.add(settings)
        await session.commit()


async def planned() -> list[tuple[str, datetime]]:
    """Every reply that the AI still wants to write: message, not before."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT args->>'message_id', scheduled_at FROM procrastinate_jobs"
                " WHERE task_name = 'ai.reply' AND status = 'todo' ORDER BY id"
            )
        )
        return [(message_id, at) for message_id, at in rows]


async def think() -> None:
    """The time has come: every planned reply is written (once, whatever it leads to)."""
    async with get_sessionmaker()() as session:
        rows = await session.scalars(
            text(
                "UPDATE procrastinate_jobs SET status = 'succeeded' WHERE task_name = 'ai.reply'"
                " AND status = 'todo' RETURNING args->>'message_id'"
            )
        )
        found = list(rows)
        await session.commit()
    for message_id in found:
        await reply(message_id)


async def classify_now() -> int:
    """The wait after the customer's messages is over. Gives how many jobs there were."""
    async with get_sessionmaker()() as session:
        rows = await session.scalars(
            text(
                "UPDATE procrastinate_jobs SET status = 'succeeded'"
                " WHERE task_name = 'tagging.classify' AND status = 'todo'"
                " RETURNING args->>'message_id'"
            )
        )
        found = list(rows)
        await session.commit()
    for message_id in found:
        await classify(message_id)
    return len(found)


async def said(who: Person, wid: str, chat_id: str, sender: str = "ai") -> list[str | None]:
    """What the customer got from the AI, oldest first."""
    found = await messages(who, wid, chat_id)
    return [one["text"] for one in reversed(found) if one["sender"]["type"] == sender]
