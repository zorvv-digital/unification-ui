"""What the agent may use while it answers. Features add their own tools with `ai_tool`.

A tool gets the business and the chat from the code, never from the AI. A tool that does something
for the customer only notes it in `ToolContext`: it happens when the reply leaves, or not at all.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal
from uuid import UUID

from app.ports.agent_runtime import Tool


@dataclass(frozen=True)
class FileToSend:
    storage_key: str
    mime: str
    filename: str


@dataclass(frozen=True)
class WantedHandover:
    reason: str
    message: str


@dataclass
class ToolContext:
    workspace_id: UUID
    timezone: str
    files: list[FileToSend] = field(default_factory=list)
    handover: WantedHandover | None = None


ToolMaker = Callable[[ToolContext], Tool]
_makers: list[tuple[ToolMaker, bool]] = []


def ai_tool(kind: Literal["reads", "acts"]) -> Callable[[ToolMaker], ToolMaker]:
    """Registers a tool. One that `acts` is left out of a draft: there a person does it."""

    def register(make: ToolMaker) -> ToolMaker:
        _makers.append((make, kind == "acts"))
        return make

    return register


def tools_for(context: ToolContext, *, only_reading: bool = False) -> list[Tool]:
    return [make(context) for make, acts in _makers if not (acts and only_reading)]
