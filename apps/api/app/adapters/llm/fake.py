import re
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from app.ports.llm import LLM, Answer, ChatMessage, LlmError, Model, Tokens

TEST_MODEL = Model(provider="fake", name="test-ai", key="")


@dataclass
class FakeLLM(LLM):
    """Stand-in: gives the next of `answers`, or raises it. Tests read `asked`.

    Without a plan it plays the tagging AI for people who build screens: a customer who writes the
    name of a tag gets it.
    """

    answers: list[BaseModel | Exception] = field(default_factory=list)
    asked: list[list[ChatMessage]] = field(default_factory=list)

    async def model(self, workspace_id: UUID) -> Model:
        return TEST_MODEL

    async def structured[T: BaseModel](
        self, workspace_id: UUID, messages: list[ChatMessage], schema: type[T]
    ) -> Answer[T]:
        self.asked.append(messages)
        if self.answers:
            planned = self.answers.pop(0)
            if isinstance(planned, Exception):
                raise planned
            answer = planned.model_dump()
        elif "add" in schema.model_fields:
            answer = _play_tagging(messages[-1].text)
        else:
            raise LlmError("The test AI has no answer ready")
        return Answer(schema.model_validate(answer), TEST_MODEL, Tokens(10, 5))


def _play_tagging(asked: str) -> dict[str, Any]:
    tags, chat = asked.split("<chat>")
    said = " ".join(re.findall(r"^Customer: (.*)$", chat, re.MULTILINE)).lower()
    named = re.findall(r'^- ([0-9a-f-]{36}) "([^"]*)"', tags, re.MULTILINE)
    return {
        "add": [{"tag_id": id, "confidence": 0.95} for id, name in named if name.lower() in said]
    }
