from dataclasses import dataclass, field
from uuid import UUID

from pydantic import BaseModel

from app.ports.llm import LLM, Answer, ChatMessage, LlmError, Model, Tokens

TEST_MODEL = Model(provider="fake", name="test-ai", key="")


@dataclass
class FakeLLM(LLM):
    """Stand-in: gives the next of `answers`, or raises it. Tests read `asked`."""

    answers: list[BaseModel | Exception] = field(default_factory=list)
    asked: list[list[ChatMessage]] = field(default_factory=list)

    async def model(self, workspace_id: UUID) -> Model:
        return TEST_MODEL

    async def structured[T: BaseModel](
        self, workspace_id: UUID, messages: list[ChatMessage], schema: type[T]
    ) -> Answer[T]:
        self.asked.append(messages)
        if not self.answers:
            raise LlmError("The test AI has no answer ready")
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return Answer(schema.model_validate(answer.model_dump()), TEST_MODEL, Tokens(10, 5))
