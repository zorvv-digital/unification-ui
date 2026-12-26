"""The AI in tests: `ai.will("Hello")` plans its next answer, `answers()` lets the jobs run."""

from typing import Any
from uuid import UUID

from app.adapters.agent_runtime.fake import FakeAgentRuntime, Turn
from app.core.db import get_sessionmaker
from app.modules.ai.models import Agent
from app.modules.ai.tools import ToolContext, tools_for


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
    """As if the business had set up its agent in the playground."""
    async with get_sessionmaker()() as session:
        role = {"role": "You are Noor, a friendly salesperson."}
        session.add(Agent(workspace_id=UUID(wid), name="Noor", sections=role | sections))
        await session.commit()


async def use_tool(wid: str, name: str, /, **arguments: Any) -> tuple[str, ToolContext]:
    """What the AI of this business gets back, and what will happen when its reply leaves."""
    context = ToolContext(UUID(wid), "Asia/Dubai")
    [tool] = [tool for tool in tools_for(context) if tool.name == name]
    return await tool.call(arguments), context
