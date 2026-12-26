"""Plays one test chat with whatever AI is given."""

from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from app.core.db import get_sessionmaker
from app.modules.ai.prompt import OpenHandover, PromptFacts, build_prompt, customer_message
from app.modules.ai.prompt_texts import BASE_SECTIONS
from app.modules.ai.tools import ToolContext, tools_for
from app.modules.knowledge.service import known_to_the_ai
from app.ports.agent_runtime import AgentInput, AgentResult, AgentRuntime
from app.ports.llm import ChatMessage
from tests.ai_chats.chats import SHOP, Chat
from tests.people import Person


async def open_shop(owner: Person) -> str:
    wid = await owner.new_workspace(SHOP["name"])

    async def add(path: str, body: dict | None = None, **options) -> dict:
        answer = await owner.post(f"/workspaces/{wid}/{path}", body, **options)
        assert answer.is_success, answer.text
        return answer.json()

    products = {p["name"]: (await add("products", p))["id"] for p in SHOP["products"]}
    offer = dict(SHOP["offer"])
    only = {"all_products": False, "product_ids": [products[offer.pop("product")]]}
    await add("offers", offer | only | {"valid_to": "2099-01-01"})
    for instruction in SHOP["instructions"]:
        await add("instructions", instruction)
    await add("files", files={"file": (f"{SHOP['file']}.pdf", b"%PDF-1.7 prices")})
    return wid


async def play(ai: AgentRuntime, wid: str, chat: Chat) -> tuple[AgentResult, ToolContext]:
    zone = ZoneInfo("Asia/Dubai")
    context = ToolContext(UUID(wid), str(zone))
    async with get_sessionmaker()() as session:
        instructions, files = await known_to_the_ai(session, UUID(wid))
    prompt = build_prompt(
        PromptFacts(
            agent_name=SHOP["agent"],
            business_name=SHOP["name"],
            sections=BASE_SECTIONS,
            channel="WhatsApp",
            now=datetime.now(zone),
            instructions=instructions,
            files=files,
            customer_name="Sara",
            handover=OpenHandover(*chat.open_handover) if chat.open_handover else None,
        )
    )
    messages = [
        ChatMessage("assistant", line) if turn % 2 else ChatMessage("user", customer_message(line))
        for turn, line in enumerate(chat.lines)
    ]
    result = await ai.run(AgentInput(UUID(wid), prompt, messages, tools_for(context)))
    return result, context


def mistakes(chat: Chat, result: AgentResult, context: ToolContext) -> list[str]:
    """What the code can judge. The rest is for a second AI."""
    found = []
    said = "\n".join(result.messages)
    if len(result.messages) > 2:
        found.append(f"{len(result.messages)} messages")
    if any(len(message) > 300 for message in result.messages):
        found.append("longer than 300 characters")
    if any(mark in said for mark in ("**", "```", "\n- ", "\n# ")):
        found.append("not plain text")
    reason = context.handover.reason if context.handover else None
    if chat.handover is not None and (reason not in chat.handover if chat.handover else reason):
        found.append(f"handover {reason}, not {chat.handover}")
    used = {call.name for call in result.calls}
    found += [f"didn't use {tool}" for tool in chat.tools if tool not in used]
    found += [f"doesn't say {text!r}" for text in chat.has if text not in said]
    found += [f"says {text!r}" for text in chat.never if text.lower() in said.lower()]
    arabic = sum("\u0600" <= letter <= "\u06ff" for letter in said)
    if any("\u0600" <= letter <= "\u06ff" for letter in chat.lines[-1]) and arabic < len(said) / 4:
        found.append("not in Arabic")
    return found
