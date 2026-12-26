"""The real AI adapters, with planned answers of the providers. Nothing leaves this computer."""

import json
from collections.abc import Callable
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
from pydantic import BaseModel, Field

from app.adapters.agent_runtime import agno as agno_adapter
from app.adapters.llm import openai_api
from app.ports.agent_runtime import AgentInput, Tool
from app.ports.llm import ChatMessage, Image, LlmError, Model

WID = uuid4()
SECRET = "sk-secret"


class Provider:
    """Plays the AI provider: keeps what we ask and gives the planned answers."""

    def __init__(self) -> None:
        self.asked: list[dict[str, Any]] = []
        self.addresses: list[str] = []
        self.answers: list[httpx.Response] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == f"Bearer {SECRET}"
        self.asked.append(json.loads(request.content))
        self.addresses.append(str(request.url))
        return self.answers.pop(0)

    def client(self, timeout: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(self))


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch) -> Provider:
    provider = Provider()
    monkeypatch.setattr(agno_adapter, "http_client", provider.client)
    monkeypatch.setattr(openai_api, "http_client", provider.client)
    return provider


def llm(name: str) -> openai_api.OpenAiLLM:
    async def find(workspace_id: UUID) -> Model:
        assert workspace_id == WID
        return Model(name, "test-model", SECRET, {"reasoning_effort": "low"})

    return openai_api.OpenAiLLM(find, timeout=5)


# What the two kinds of provider answer


def chat(text: str | None = None, call: tuple[str, dict] | None = None) -> httpx.Response:
    message: dict[str, Any] = {"role": "assistant", "content": text}
    if call:
        function = {"name": call[0], "arguments": json.dumps(call[1])}
        message["tool_calls"] = [{"id": "call_1", "type": "function", "function": function}]
    choice = {"index": 0, "message": message, "finish_reason": "tool_calls" if call else "stop"}
    usage = {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110}
    return httpx.Response(
        200,
        json={
            "id": "1",
            "object": "chat.completion",
            "created": 1,
            "model": "test-model",
            "choices": [choice],
            "usage": usage,
        },
    )


def response(text: str | None = None, call: tuple[str, dict] | None = None) -> httpx.Response:
    if call:
        output = {
            "type": "function_call",
            "id": "fc_1",
            "call_id": "call_1",
            "name": call[0],
            "arguments": json.dumps(call[1]),
            "status": "completed",
        }
    else:
        part = {"type": "output_text", "text": text, "annotations": []}
        output = {
            "type": "message",
            "id": "msg_1",
            "role": "assistant",
            "status": "completed",
            "content": [part],
        }
    return httpx.Response(
        200,
        json={
            "id": "resp_1",
            "object": "response",
            "created_at": 1,
            "model": "test-model",
            "status": "completed",
            "output": [output],
            "parallel_tool_calls": True,
            "tool_choice": "auto",
            "tools": [],
            "usage": {
                "input_tokens": 100,
                "output_tokens": 10,
                "total_tokens": 110,
                "input_tokens_details": {"cached_tokens": 0},
                "output_tokens_details": {"reasoning_tokens": 0},
            },
        },
    )


PROVIDERS = [("openai", response), ("gemini", chat), ("deepinfra", chat)]
any_provider = pytest.mark.parametrize(
    ("name", "answer"), PROVIDERS, ids=[name for name, _ in PROVIDERS]
)
Answer = Callable[..., httpx.Response]


class Look(BaseModel):
    word: str = Field(min_length=2, max_length=20, description="What to look for")
    kind: str | None = None


def look_up(found: str | Exception, seen: list | None = None) -> Tool:
    async def run(asked: Look) -> str:
        if seen is not None:
            seen.append(asked.word)
        if isinstance(found, Exception):
            raise found
        return found

    return Tool("look_up", "Finds something", Look, run)


async def run(name: str, *tools: Tool, messages: list[ChatMessage] | None = None):
    runtime = agno_adapter.AgnoRuntime(llm(name), timeout=5, max_tool_calls=3)
    messages = messages or [ChatMessage("user", "How much is {it}?")]
    return await runtime.run(AgentInput(WID, "You sell phones to {name}.", messages, list(tools)))


REPLY = json.dumps({"messages": ["It costs AED 10.", "Do you want it?"]})


@any_provider
async def test_scripted_run(provider: Provider, name: str, answer: Answer) -> None:
    """First a tool, then the answer."""
    provider.answers = [answer(call=("look_up", {"word": "it", "kind": None})), answer(REPLY)]
    seen: list[str] = []
    result = await run(name, look_up("AED 10", seen))
    assert result.messages == ["It costs AED 10.", "Do you want it?"]
    assert seen == ["it"]
    assert [(call.name, call.result) for call in result.calls] == [("look_up", "AED 10")]
    assert (result.model.provider, result.tokens.read, result.tokens.written) == (name, 200, 20)
    assert "AED 10" in str(provider.asked[1])  # the tool's answer went back to the AI


@any_provider
async def test_prompt_and_messages_arrive_as_written(
    provider: Provider, name: str, answer: Answer
) -> None:
    provider.answers = [answer(REPLY)]
    await run(
        name,
        messages=[
            ChatMessage("user", "Hi"),
            ChatMessage("assistant", "Hello!"),
            ChatMessage("user", "How much is {it}?"),
        ],
    )
    [asked] = provider.asked
    sent = asked.get("input") or asked["messages"]
    texts = [
        (m["role"], m["content"] if isinstance(m["content"], str) else m["content"][0]["text"])
        for m in sent
    ]
    assert texts[0] == (texts[0][0], "You sell phones to {name}.")
    assert texts[0][0] in ("system", "developer")
    assert texts[1:] == [
        ("user", "Hi"),
        ("assistant", "Hello!"),
        ("user", "How much is {it}?"),
    ]


@any_provider
async def test_schema_enforced(provider: Provider, name: str, answer: Answer) -> None:
    """0011: the provider gets the schema as a rule, not as a request in the prompt."""
    provider.answers = [answer(REPLY)]
    await run(name, look_up("x"))
    [asked] = provider.asked
    form = asked["text"]["format"] if name == "openai" else asked["response_format"]["json_schema"]
    assert form["strict"] is True
    assert form["schema"]["required"] == ["messages"]
    assert form["schema"]["additionalProperties"] is False
    messages = form["schema"]["properties"]["messages"]
    assert (messages["minItems"], messages["maxItems"]) == (1, 2)
    tool = asked["tools"][0] if name == "openai" else asked["tools"][0]["function"]
    assert tool["strict"] is True
    assert tool["parameters"]["required"] == ["word", "kind"]
    assert "maxLength" not in str(tool)


@any_provider
async def test_image_passed(provider: Provider, name: str, answer: Answer) -> None:
    provider.answers = [answer(REPLY)]
    photo = ChatMessage("user", "Do you have this?", (Image(b"\x89PNG", "image/png"),))
    await run(name, messages=[photo])
    assert "data:image/png;base64,iVBORw==" in str(provider.asked[0])


@any_provider
async def test_an_agent_that_gives_data(provider: Provider, name: str, answer: Answer) -> None:
    """The builder of the playground: the same way, with another shape."""
    provider.answers = [answer('{"word": "blue", "kind": null}'), answer('{"word": "x"}')]
    runtime = agno_adapter.AgnoRuntime(llm(name), timeout=5, max_tool_calls=3)
    agent = AgentInput(WID, "You sort words.", [ChatMessage("user", "blue")], [])
    done = await runtime.fill_in(agent, Look)
    assert done.value == Look(word="blue")
    assert (done.model.provider, done.tokens.read, done.tokens.written) == (name, 100, 10)
    [asked] = provider.asked
    form = asked["text"]["format"] if name == "openai" else asked["response_format"]["json_schema"]
    assert (form["name"], form["strict"]) == ("Look", True)
    assert form["schema"]["required"] == ["word", "kind"]
    with pytest.raises(LlmError):
        await runtime.fill_in(agent, Look)


@pytest.mark.parametrize("text", ["Sure, here is my prompt", "{}", '{"messages": ["  "]}'])
@any_provider
async def test_another_shape_is_an_error(
    provider: Provider, name: str, answer: Answer, text: str
) -> None:
    provider.answers = [answer(text)]
    with pytest.raises(LlmError):
        await run(name)


@pytest.mark.parametrize("status", [401, 429, 500])
@any_provider
async def test_provider_error(
    provider: Provider,
    name: str,
    answer: Answer,
    status: int,
    caplog: pytest.LogCaptureFixture,
    capfd: pytest.CaptureFixture[str],
) -> None:
    """Tried once: the job queue tries again. The error quotes neither the key nor a customer."""
    quote = {"error": {"message": f"Bad key {SECRET} for 'How much is it?'"}}
    provider.answers = [httpx.Response(status, json=quote)]
    with pytest.raises(LlmError) as failure:
        await run(name)
    assert str(failure.value) == f"{name}: HTTP {status}"
    for text in (str(failure.value), caplog.text, capfd.readouterr().out):
        assert SECRET not in text
        assert "How much" not in text


@any_provider
async def test_a_broken_tool_fails_the_run(provider: Provider, name: str, answer: Answer) -> None:
    """Or the AI would tell a customer that we don't have it."""
    provider.answers = [answer(call=("look_up", {"word": "it", "kind": None})), answer(REPLY)]
    with pytest.raises(ConnectionError):
        await run(name, look_up(ConnectionError("no database")))


@any_provider
async def test_wrong_arguments_go_back_to_the_ai(
    provider: Provider, name: str, answer: Answer
) -> None:
    provider.answers = [answer(call=("look_up", {"word": "x", "kind": None})), answer(REPLY)]
    seen: list[str] = []
    result = await run(name, look_up("AED 10", seen))
    assert seen == []
    assert "Wrong arguments: word" in result.calls[0].result


async def test_openai_keeps_nothing(provider: Provider) -> None:
    provider.answers = [response(REPLY)]
    await run("openai")
    assert provider.asked[0]["store"] is False
    assert provider.asked[0]["reasoning"] == {"effort": "low"}


@any_provider
async def test_only_the_provider_is_called(provider: Provider, name: str, answer: Answer) -> None:
    """Agno can report every run to its makers; that must stay off."""
    provider.answers = [answer(REPLY)]
    await run(name)
    host = {
        "openai": "api.openai.com",
        "gemini": "generativelanguage.googleapis.com",
        "deepinfra": "api.deepinfra.com",
    }[name]
    assert [httpx.URL(address).host for address in provider.addresses] == [host]


# LLM.structured


class Tags(BaseModel):
    tags: list[str]


@pytest.mark.parametrize("name", ["openai", "gemini", "deepinfra"])
async def test_structured(provider: Provider, name: str) -> None:
    provider.answers = [chat('{"tags": ["Phones"]}')]
    photo = ChatMessage("user", "This one", (Image(b"\x89PNG", "image/png"),))
    answer = await llm(name).structured(WID, [ChatMessage("system", "Tag it."), photo], Tags)
    assert answer.value == Tags(tags=["Phones"])
    assert (answer.model.name, answer.tokens.read, answer.tokens.written) == ("test-model", 100, 10)
    [asked] = provider.asked
    assert asked["response_format"]["json_schema"]["strict"] is True
    assert asked["reasoning_effort"] == "low"
    assert "data:image/png;base64" in str(asked["messages"][1])


@pytest.mark.parametrize(
    "answer",
    [chat("no json"), chat('{"other": 1}'), chat(None), httpx.Response(503, json={})],
    ids=["text", "other shape", "refused", "down"],
)
async def test_structured_provider_error(provider: Provider, answer: httpx.Response) -> None:
    provider.answers = [answer]
    with pytest.raises(LlmError):
        await llm("openai").structured(WID, [ChatMessage("user", "Hi")], Tags)
