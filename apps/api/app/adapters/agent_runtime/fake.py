import json
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel

from app.adapters.llm.fake import TEST_MODEL
from app.ports.agent_runtime import AgentInput, AgentResult, AgentRuntime, ToolCall
from app.ports.llm import Answer, LlmError, Tokens


@dataclass
class Turn:
    """One planned run: first the tools, then the messages (or the error)."""

    messages: list[str]
    calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    error: Exception | None = None
    meanwhile: Callable[[], Awaitable[Any]] | None = None
    """Something that happens while the AI is writing."""


@dataclass
class FakeAgentRuntime(AgentRuntime):
    """Stand-in for the AI: no key, no internet. Tests plan its `turns` and read `inputs`.

    Without a plan it plays a simple salesperson for people who build screens. The customer writes:
    "fail" -> the AI can't answer; "person" or "buy" -> a handover; anything else -> it looks for
    products and offers with these words.

    As the builder of the playground: "fail" -> an error; "person" -> it refuses, like for a locked
    rule; anything else -> it adds the feedback to the style.
    """

    turns: list[Turn] = field(default_factory=list)
    answers: list[BaseModel | Exception | Callable[[], Awaitable[BaseModel]]] = field(
        default_factory=list
    )
    """Planned for `fill_in`. A function can do something while the AI is writing."""
    inputs: list[AgentInput] = field(default_factory=list)
    results: list[ToolCall] = field(default_factory=list)

    async def run(self, agent: AgentInput) -> AgentResult:
        self.inputs.append(agent)
        calls: list[ToolCall] = []
        tools = {tool.name: tool for tool in agent.tools}

        async def use(name: str, /, **arguments: Any) -> str:
            result = await tools[name].call(arguments)
            calls.append(ToolCall(name, arguments, result))
            self.results.append(calls[-1])
            return result

        if self.turns:
            turn = self.turns.pop(0)
            for name, arguments in turn.calls:
                await use(name, **arguments)
            if turn.meanwhile:
                await turn.meanwhile()
            if turn.error:
                raise turn.error
            messages = turn.messages
        else:
            messages = [await self._play(agent, tools, use)]
        return AgentResult(messages, TEST_MODEL, Tokens(100, 20), calls)

    async def fill_in[T: BaseModel](self, agent: AgentInput, schema: type[T]) -> Answer[T]:
        self.inputs.append(agent)
        if not self.answers:
            answer = _play_builder(agent.messages[0].text)
        else:
            planned = self.answers.pop(0)
            if isinstance(planned, Exception):
                raise planned
            answer = (planned if isinstance(planned, BaseModel) else await planned()).model_dump()
        return Answer(schema.model_validate(answer), TEST_MODEL, Tokens(100, 20))

    async def _play(self, agent: AgentInput, tools: dict[str, Any], use: Any) -> str:
        asked = next((m.text for m in reversed(agent.messages) if m.role == "user"), "")
        words = asked.replace("<customer_message>", "").replace("</customer_message>", "").strip()
        if words.lower() == "fail":
            raise LlmError("The test AI was asked to fail")
        if "handover" in tools:
            for word, reason in {"person": "asked_for_person", "buy": "ready_to_buy"}.items():
                if word in words.lower():
                    await use("handover", reason=reason, message=f"Wrote: {words}"[:300])
                    return "I've asked our team. Someone will reply here soon."
        found = json.loads(await use("search_products", query=words[:100], category=None))
        if not found["products"]:
            return "This is the test AI. I found no product for that. Shall I ask our team?"
        product = found["products"][0]
        price = f"AED {product['price_aed']}" if product["price_aed"] else "no price yet"
        text = f"This is the test AI. {product['name']}: {price}."
        offers = json.loads(await use("find_offers", product_id=product["id"]))["offers"]
        return f"{text} Offer: {offers[0]['title']}." if offers else text


def _play_builder(asked: str) -> dict[str, Any]:
    def part(name: str) -> str:
        return re.search(rf"<{name}>\n(.*?)\n</{name}>", asked, re.DOTALL)[1]

    feedback = part("feedback")
    if feedback.lower() == "fail":
        raise LlmError("The test AI was asked to fail")
    answer = {"changes": [], "summary": "", "cannot_do": None}
    if "person" in feedback.lower():
        reason = "This can't be changed: the AI must always let customers reach a person."
        return answer | {"cannot_do": reason}
    change = {"section": "style", "new_text": f"{part('style')}\n- {feedback}"}
    return answer | {"changes": [change], "summary": f"The test AI added: {feedback}"}
