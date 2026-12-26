import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

import httpx
from agno.agent import Agent
from agno.media import Image
from agno.models.base import Model as AgnoModel
from agno.models.message import Message
from agno.models.openai import OpenAIResponses
from agno.models.openai.like import OpenAILike
from agno.run.base import RunStatus
from agno.tools.function import Function
from pydantic import BaseModel, Field, ValidationError

from app.adapters.llm.providers import ADDRESSES, failed, http_client, strict_schema
from app.ports.agent_runtime import AgentInput, AgentResult, AgentRuntime, Tool, ToolCall
from app.ports.llm import LLM, Answer, ChatMessage, LlmError, Model, Tokens

# Its log quotes what the provider answers, and that may hold a key or a customer's words.
logging.getLogger("agno").disabled = True


class Reply(BaseModel):
    """What the customer gets."""

    messages: list[str] = Field(
        min_length=1,
        max_length=2,
        description="One or two short chat messages, each at most 300 characters.",
    )


def _model(model: Model, http: httpx.AsyncClient) -> AgnoModel:
    options: dict[str, Any] = {
        "id": model.name,
        "api_key": model.key,
        "http_client": http,
        "max_retries": 0,  # the job queue tries again
        **model.params,
    }
    if model.provider == "openai":
        # OpenAI's newer models use tools only through this API. Nothing is kept there.
        return OpenAIResponses(store=False, **options)
    return OpenAILike(provider=model.provider, base_url=ADDRESSES[model.provider], **options)


def _message(message: ChatMessage) -> Message:
    images = [Image(content=one.data, mime_type=one.mime) for one in message.images]
    return Message(role=message.role, content=message.text, images=images or None)


class AgnoRuntime(AgentRuntime):
    def __init__(self, llm: LLM, *, timeout: float, max_tool_calls: int) -> None:
        self._llm = llm
        self._timeout = timeout
        self._max_tool_calls = max_tool_calls

    async def run(self, agent: AgentInput) -> AgentResult:
        calls: list[ToolCall] = []
        answer = await self._run(agent, Reply, calls)
        messages = [text.strip() for text in answer.value.messages if text.strip()]
        if not messages:
            raise LlmError(f"{answer.model.provider}: an empty reply")
        return AgentResult(messages, answer.model, answer.tokens, calls)

    async def fill_in[T: BaseModel](self, agent: AgentInput, schema: type[T]) -> Answer[T]:
        return await self._run(agent, schema, [])

    async def _run[T: BaseModel](
        self, agent: AgentInput, schema: type[T], calls: list[ToolCall]
    ) -> Answer[T]:
        model = await self._llm.model(agent.workspace_id)
        problems: list[Exception] = []
        statuses: list[int] = []

        async def note_status(response: httpx.Response) -> None:
            statuses.append(response.status_code)

        def entrypoint(tool: Tool) -> Callable[..., Awaitable[str]]:
            async def call(**arguments: Any) -> str:
                try:
                    result = await tool.call(arguments)
                except Exception as problem:
                    # Agno would tell the agent and go on; then it could say "we don't have it".
                    problems.append(problem)
                    raise
                calls.append(ToolCall(tool.name, arguments, result))
                return result

            return call

        async with http_client(self._timeout) as http:
            http.event_hooks = {"response": [note_status]}
            runner = Agent(
                model=_model(model, http),
                system_message=agent.prompt,
                tools=[
                    Function(
                        name=tool.name,
                        description=tool.description,
                        parameters=strict_schema(tool.parameters),
                        strict=True,
                        entrypoint=entrypoint(tool),
                        skip_entrypoint_processing=True,
                    )
                    for tool in agent.tools
                ],
                tool_call_limit=self._max_tool_calls,
                output_schema={
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema.__name__,
                        "schema": strict_schema(schema),
                        "strict": True,
                    },
                },
                resolve_in_context=False,  # a "{name}" in a text stays as it is
                telemetry=False,
            )
            try:
                done = await runner.arun(input=[_message(message) for message in agent.messages])
            except Exception as error:
                raise failed(model.provider, error) from None
        if problems:
            raise problems[0]
        if done.status != RunStatus.completed:
            why = f"HTTP {statuses[-1]}" if statuses else "no answer"
            raise LlmError(f"{model.provider}: {why}")
        used = done.metrics
        return Answer(
            value=_read(model.provider, done.content, schema),
            model=model,
            tokens=Tokens(used.input_tokens, used.output_tokens) if used else Tokens(),
        )


def _read[T: BaseModel](provider: str, content: Any, schema: type[T]) -> T:
    try:
        return schema.model_validate(json.loads(content) if isinstance(content, str) else content)
    except (ValueError, ValidationError):
        raise LlmError(f"{provider}: the reply isn't in the asked shape") from None
