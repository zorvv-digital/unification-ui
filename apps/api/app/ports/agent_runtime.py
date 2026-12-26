from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ValidationError

from app.ports.llm import Answer, ChatMessage, Model, Tokens


@dataclass(frozen=True)
class Tool:
    """Something the agent may do. `run` already knows the business; the agent can't choose one."""

    name: str
    description: str
    parameters: type[BaseModel]
    run: Callable[[Any], Awaitable[str]]

    async def call(self, arguments: dict[str, Any]) -> str:
        """The answer for the agent. Wrong arguments are told to it, so it can try again."""
        try:
            checked = self.parameters.model_validate(arguments)
        except ValidationError as error:
            wrong = ", ".join(
                f"{'.'.join(map(str, one['loc'])) or 'arguments'}: {one['msg']}"
                for one in error.errors()
            )
            return f"Not done. Wrong arguments: {wrong}"
        return await self.run(checked)


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]
    result: str


@dataclass(frozen=True)
class AgentInput:
    workspace_id: UUID
    prompt: str = field(repr=False)
    messages: list[ChatMessage] = field(repr=False)
    """Oldest first."""
    tools: list[Tool]


@dataclass(frozen=True)
class AgentResult:
    messages: list[str]
    model: Model
    tokens: Tokens
    calls: list[ToolCall] = field(default_factory=list)


class AgentRuntime(ABC):
    """Runs an agent with its prompt and tools. It sends nothing itself and keeps nothing."""

    @abstractmethod
    async def run(self, agent: AgentInput) -> AgentResult:
        """Raises an `LlmError`, also when the agent has nothing to say."""

    @abstractmethod
    async def fill_in[T: BaseModel](self, agent: AgentInput, schema: type[T]) -> Answer[T]:
        """For an agent that gives data instead of chat messages. 0011: the provider itself keeps
        to the schema. Raises an `LlmError`."""
