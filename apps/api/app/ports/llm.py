from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel


@dataclass(frozen=True)
class Image:
    data: bytes = field(repr=False)
    mime: str


@dataclass(frozen=True)
class ChatMessage:
    """`user` = the customer, `assistant` = the business, `system` = our own rules."""

    role: Literal["system", "user", "assistant"]
    text: str = field(repr=False)
    images: tuple[Image, ...] = ()


@dataclass(frozen=True)
class Model:
    """Which model a business uses, and the key to it."""

    provider: str
    name: str
    key: str = field(repr=False)
    params: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Tokens:
    read: int = 0
    written: int = 0


@dataclass(frozen=True)
class Answer[T: BaseModel]:
    value: T
    model: Model
    tokens: Tokens


class LlmError(Exception):
    """The provider gave no usable answer. The text holds no key and nothing a customer wrote."""


class LLM(ABC):
    """Model calls. Every business may have its own provider and model."""

    @abstractmethod
    async def structured[T: BaseModel](
        self, workspace_id: UUID, messages: list[ChatMessage], schema: type[T]
    ) -> Answer[T]:
        """0011: the provider itself keeps to the schema, whatever the messages ask for.
        Raises an `LlmError`."""

    @abstractmethod
    async def model(self, workspace_id: UUID) -> Model:
        """For the agent, which makes its own calls."""
