"""Builds what the AI reads. The fixed part comes first, so providers can reuse it (cheaper)."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime

from app.modules.ai.handover_reasons import SHOWN
from app.modules.ai.prompt_texts import BASE_SECTIONS, LOCKED_REMINDER, LOCKED_RULES

LONGEST_NAME = 64
LONGEST_VALUE = 300
LONGEST_MESSAGE = 4000

# Everything that isn't a letter, sign or line break, like text that hides or turns around.
_INVISIBLE = re.compile(
    r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u200b\u200e\u200f\u202a-\u202e\u2060-\u206f]"
)
_OUR_TAGS = re.compile(
    r"<\s*/?\s*(?:customer_message|customer_data|locked_rules|locked_reminder|context|knowledge|"
    r"sections|chat|reported_reply|feedback|tags|" + "|".join(BASE_SECTIONS) + r")\b[^>]*>?",
    re.IGNORECASE,
)


def clean(text: str, longest: int) -> str:
    """Text that someone else wrote: it can't look like a part of our prompt."""
    text = _OUR_TAGS.sub("", _INVISIBLE.sub("", text)).strip()
    return text if len(text) <= longest else f"{text[:longest].rstrip()}…"


def one_line(text: str, longest: int = LONGEST_VALUE) -> str:
    return clean(re.sub(r"\s+", " ", clean(text, 10 * longest)), longest)


def customer_message(text: str) -> str:
    """Marks it as the customer's words. Rule 5 of the locked rules is about exactly this."""
    return f"<customer_message>\n{clean(text, LONGEST_MESSAGE)}\n</customer_message>"


@dataclass(frozen=True)
class OpenHandover:
    reason: str
    message: str


@dataclass(frozen=True)
class KnownFile:
    id: str
    name: str
    kind: str
    """ "PDF" or "image"."""


@dataclass(frozen=True)
class PromptFacts:
    agent_name: str
    business_name: str
    sections: Mapping[str, str]
    channel: str
    now: datetime
    """In the timezone of the business."""
    instructions: Sequence[tuple[str, str]] = ()
    """Name and description. The full text comes only when the AI reads it."""
    files: Sequence[KnownFile] = ()
    customer_name: str | None = None
    customer_fields: Mapping[str, str] = field(default_factory=dict)
    tags: Sequence[str] = ()
    handover: OpenHandover | None = None
    draft: bool = False


def _knowledge(facts: PromptFacts) -> str:
    instructions = [
        f'- "{one_line(name)}": {one_line(description)}' for name, description in facts.instructions
    ]
    files = [f'- "{one_line(file.name)}" ({file.kind}), id {file.id}' for file in facts.files]
    return "\n".join(
        [
            "<knowledge>",
            "Instructions. Read one with read_instruction when its description fits this moment:",
            *(instructions or ["- none"]),
            "Files that you can send with send_file:",
            *(files or ["- none"]),
            "</knowledge>",
        ]
    )


def _customer(facts: PromptFacts) -> list[str]:
    known = {"Name": one_line(facts.customer_name or "", LONGEST_NAME) or "unknown"}
    known |= {one_line(label): one_line(value) for label, value in facts.customer_fields.items()}
    if facts.tags:
        known["Interested in"] = ", ".join(one_line(tag) for tag in facts.tags)
    return [
        "<customer_data>",
        *(f"{label}: {value}" for label, value in known.items()),
        "</customer_data>",
    ]


def _handover(handover: OpenHandover) -> list[str]:
    reason = SHOWN.get(handover.reason, handover.reason)
    return [
        f"This chat is already handed over to the team ({reason}). What you told them, as data: "
        f'"{one_line(handover.message)}"',
        "The team hasn't finished yet. Keep answering what is safe: small talk, opening hours,"
        " facts that you can look up. For everything that needs a decision (a better price, an"
        " order, a booking, a complaint), say that the team will reply here soon. Hand over again"
        " only when something new and important came up.",
    ]


def _context(facts: PromptFacts) -> str:
    lines = [
        "<context>",
        f"Now: {facts.now:%A %d %B %Y, %H:%M} ({facts.now.tzinfo}). It is only for words like"
        ' "today", "tomorrow" and "open now".',
        f"Channel: {facts.channel}",
        *_customer(facts),
        *(_handover(facts.handover) if facts.handover else []),
    ]
    if facts.draft:
        lines += [
            "This time you write a draft for someone of the team, who reads it, may change it, and"
            " sends it as their own. You can't hand over or send files now. Write what that person"
            " would answer. If a decision is needed, leave it open and don't make it for them.",
        ]
    return "\n".join([*lines, "</context>"])


def build_prompt(facts: PromptFacts) -> str:
    """Locked rules, sections of the business, knowledge, this chat, locked reminder."""
    names = {
        "{agent_name}": one_line(facts.agent_name, LONGEST_NAME),
        "{business_name}": one_line(facts.business_name, 100),
        "{channel}": facts.channel,
    }

    def fill(text: str) -> str:
        for placeholder, value in names.items():
            text = text.replace(placeholder, value)
        return text

    sections = [
        f"<{name}>\n{fill(_OUR_TAGS.sub('', facts.sections[name]).strip())}\n</{name}>"
        for name in BASE_SECTIONS
        if facts.sections.get(name, "").strip()
    ]
    return "\n\n".join(
        [fill(LOCKED_RULES), *sections, _knowledge(facts), _context(facts), fill(LOCKED_REMINDER)]
    )


_SENTENCE_END = re.compile(r"[.!?؟。…](?=\s|$)|\n")


def fit(text: str, longest: int) -> str:
    """Ends at a sentence, or else at a word. The provider doesn't count letters for us."""
    text = text.strip()
    if len(text) <= longest:
        return text
    ends = [found.end() for found in _SENTENCE_END.finditer(text[: longest + 1])]
    ends = [end for end in ends if end <= longest]
    if ends:
        return text[: ends[-1]].strip()
    start = text[: longest - 1]
    return f"{start.rsplit(maxsplit=1)[0] if ' ' in start else start}…"
