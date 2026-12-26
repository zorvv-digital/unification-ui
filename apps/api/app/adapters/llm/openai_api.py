from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel, ValidationError

from app.adapters.llm.providers import ADDRESSES, as_data_url, failed, http_client, strict_schema
from app.ports.llm import LLM, Answer, ChatMessage, LlmError, Model, Tokens


def _content(message: ChatMessage) -> Any:
    if not message.images:
        return message.text
    images = [
        {"type": "image_url", "image_url": {"url": as_data_url(image)}} for image in message.images
    ]
    return [{"type": "text", "text": message.text}, *images]


class OpenAiLLM(LLM):
    """OpenAI, and the providers that copy its API."""

    def __init__(self, find_model: Callable[[UUID], Awaitable[Model]], *, timeout: float) -> None:
        self._find_model = find_model
        self._timeout = timeout

    async def model(self, workspace_id: UUID) -> Model:
        return await self._find_model(workspace_id)

    async def structured[T: BaseModel](
        self, workspace_id: UUID, messages: list[ChatMessage], schema: type[T]
    ) -> Answer[T]:
        model = await self.model(workspace_id)
        async with http_client(self._timeout) as http:
            # The job queue tries again, not the library.
            client = AsyncOpenAI(
                api_key=model.key,
                base_url=ADDRESSES[model.provider],
                http_client=http,
                max_retries=0,
            )
            try:
                answer = await client.chat.completions.create(
                    model=model.name,
                    messages=[
                        {"role": message.role, "content": _content(message)} for message in messages
                    ],
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": schema.__name__,
                            "schema": strict_schema(schema),
                            "strict": True,
                        },
                    },
                    **model.params,
                )
            except OpenAIError as error:
                raise failed(model.provider, error) from None
        text = answer.choices[0].message.content if answer.choices else None
        if not text:
            raise LlmError(f"{model.provider}: no answer")
        try:
            value = schema.model_validate_json(text)
        except ValidationError:
            raise LlmError(f"{model.provider}: the answer isn't in the asked shape") from None
        usage = answer.usage
        tokens = Tokens(usage.prompt_tokens, usage.completion_tokens) if usage else Tokens()
        return Answer(value, model, tokens)
