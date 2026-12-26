"""The builder: a second AI that changes the sections of the sales AI after a complaint."""

import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.adapters.registry import get_agent_runtime
from app.modules.ai.prompt import clean, one_line
from app.modules.ai.prompt_texts import BASE_SECTIONS
from app.modules.playground.builder_prompt import BUILDER_PROMPT
from app.ports.agent_runtime import AgentInput
from app.ports.llm import ChatMessage, LlmError, Model, Tokens

log = logging.getLogger(__name__)

LONGEST_SECTION = 4000
TRIES = 2

SectionName = Literal["role", "business", "products", "sales_flow", "style", "handover"]


class SectionChange(BaseModel):
    section: SectionName
    new_text: str = Field(description="The whole section after the change.")


class BuilderAnswer(BaseModel):
    changes: list[SectionChange] = Field(description="Empty when `cannot_do` says why.")
    summary: str = Field(description="For the owner, one short sentence: what is different now.")
    cannot_do: str | None = Field(
        description="For the owner: why nothing changes, and what to do instead. Else null."
    )


@dataclass(frozen=True)
class Complaint:
    chat: Sequence[tuple[Literal["Customer", "AI"], str]]
    """Up to the reply, oldest first."""
    reply: str
    feedback: str


@dataclass(frozen=True)
class Improvement:
    changed: dict[str, str]
    """Only the sections that are different now. Empty: nothing changes, `summary` says why."""
    summary: str
    model: Model
    tokens: Tokens
    """Of all tries."""


class BuilderFailed(Exception):
    """Nothing may change."""


class _Unusable(Exception):
    """Tells the builder what is wrong with its answer."""


def _question(sections: Mapping[str, str], knowledge: Sequence[str], complaint: Complaint) -> str:
    """Everything in it is data. Texts of others can't look like one of the parts."""
    chat = [f"{who}: {clean(text, LONGEST_SECTION)}" for who, text in complaint.chat]
    parts = {
        "sections": "\n\n".join(
            f"<{name}>\n{text}\n</{name}>" for name in BASE_SECTIONS if (text := sections.get(name))
        ),
        "knowledge": "\n".join(f"- {one_line(name)}" for name in knowledge) or "- nothing yet",
        "chat": "\n".join(chat),
        "reported_reply": clean(complaint.reply, LONGEST_SECTION),
        "feedback": clean(complaint.feedback, LONGEST_SECTION),
    }
    return "\n\n".join(f"<{name}>\n{text}\n</{name}>" for name, text in parts.items())


def _read(answer: BuilderAnswer, sections: Mapping[str, str]) -> tuple[dict[str, str], str]:
    """The changed sections and the text for the owner. The provider already keeps to the shape;
    here are the rules that a shape can't hold."""
    if reason := (answer.cannot_do or "").strip():
        if answer.changes:
            raise _Unusable("Either change sections or say in cannot_do why not, never both.")
        return {}, reason
    changed: dict[str, str] = {}
    for change in answer.changes:
        # Twice as long, so that a text that is too long is noticed and not cut off.
        text = clean(change.new_text, 2 * LONGEST_SECTION)
        if change.section in changed:
            raise _Unusable(f"'{change.section}' is there twice. Give its whole new text once.")
        if not text:
            raise _Unusable(f"'{change.section}' is empty. Give its whole new text.")
        if len(text) > LONGEST_SECTION:
            raise _Unusable(f"'{change.section}' is longer than 4,000 characters. Shorten it.")
        changed[change.section] = text
    changed = {name: text for name, text in changed.items() if text != sections.get(name)}
    if not changed:
        raise _Unusable("Nothing is different. Change a section, or say in cannot_do why not.")
    if not answer.summary.strip():
        raise _Unusable("The summary is empty.")
    return changed, answer.summary.strip()


async def improve(
    workspace_id: UUID,
    sections: Mapping[str, str],
    knowledge: Sequence[str],
    complaint: Complaint,
) -> Improvement:
    """Changes nothing itself. After two answers that can't be used: `BuilderFailed`."""
    messages = [ChatMessage("user", _question(sections, knowledge, complaint))]
    read = written = 0
    for _ in range(TRIES):
        try:
            answer = await get_agent_runtime().fill_in(
                AgentInput(workspace_id, BUILDER_PROMPT, messages, tools=[]), BuilderAnswer
            )
        except LlmError as error:
            log.warning("The builder failed: %s", error)
            continue
        read, written = read + answer.tokens.read, written + answer.tokens.written
        try:
            changed, summary = _read(answer.value, sections)
        except _Unusable as wrong:
            log.warning("The builder's answer can't be used: %s", wrong)
            messages += [
                ChatMessage("assistant", answer.value.model_dump_json()),
                ChatMessage("user", f"This answer can't be used. {wrong} Answer again."),
            ]
            continue
        return Improvement(changed, summary, answer.model, Tokens(read, written))
    raise BuilderFailed
