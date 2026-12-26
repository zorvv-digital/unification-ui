"""The chat as the AI reads it. T2: it comes from our messages, the AI keeps nothing itself."""

from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.core.config import get_settings
from app.core.schemas import CHANNEL_NAMES
from app.modules.ai.controls import Controls
from app.modules.ai.models import Handover
from app.modules.ai.prompt import (
    LONGEST_MESSAGE,
    OpenHandover,
    PromptFacts,
    build_prompt,
    clean,
    customer_message,
)
from app.modules.ai.tools import ToolContext, tools_for
from app.modules.contacts.fields import labelled_fields
from app.modules.contacts.models import Contact
from app.modules.identity.models import Workspace
from app.modules.inbox.models import Attachment, Conversation, Message
from app.modules.inbox.service import preview
from app.modules.knowledge.service import known_to_the_ai
from app.modules.tagging.links import tags_of
from app.ports.agent_runtime import AgentInput
from app.ports.llm import ChatMessage, Image

IMAGES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
_KINDS = {
    "video": "a video",
    "document": "a file",
    "sticker": "a sticker",
    "location": "a location",
    "unsupported": "something",
}


async def open_handover(session: AsyncSession, conversation_id: UUID) -> Handover | None:
    return await session.scalar(
        select(Handover).where(
            Handover.conversation_id == conversation_id, Handover.resolved_at.is_(None)
        )
    )


def _said(message: Message, *, has_image: bool) -> str:
    """The words of the customer, or what they sent instead."""
    parts = []
    if message.type == "audio":
        transcript = message.payload.get("transcript")
        parts.append(
            f"[Voice message] {transcript}"
            if transcript
            else "[The customer sent a voice message. You can't hear it.]"
        )
    elif message.type == "image" and not has_image:
        parts.append("[The customer sent a picture. You can't see it.]")
    elif message.type == "reaction":
        parts.append("[The customer reacted with]")
    elif message.type in _KINDS:
        parts.append(f"[The customer sent {_KINDS[message.type]}. You can't see it.]")
    if message.text:
        parts.append(message.text)
    return " ".join(parts)


async def _images(
    session: AsyncSession, messages: Sequence[Message]
) -> dict[UUID, tuple[Image, ...]]:
    """The newest pictures of the customer. Older ones are only mentioned, to keep it affordable."""
    sent = [m.id for m in messages if m.direction == "in" and m.type == "image"]
    files = await session.scalars(
        select(Attachment)
        .join(Message, Attachment.message_id == Message.id)
        .where(
            Attachment.message_id.in_(sent),
            Attachment.status == "stored",
            Attachment.mime.in_(IMAGES),
        )
        .order_by(Message.sent_at.desc())
        .limit(get_settings().ai_history_images)
    )
    return {
        file.message_id: (Image(await get_storage().read(file.storage_key), file.mime),)
        for file in files
    }


async def read_chat(
    session: AsyncSession, conversation: Conversation, limit: int, *, with_images: bool = False
) -> list[ChatMessage]:
    """The last messages, oldest first, as plain text. Notes of the team stay out: the AI could
    repeat them."""
    newest = await session.scalars(
        select(Message)
        .where(
            Message.conversation_id == conversation.id,
            Message.direction != "note",
            Message.status != "failed",
            ~Message.payload.has_key("deleted"),
        )
        .order_by(Message.sent_at.desc(), Message.created_at.desc())
        .limit(limit)
    )
    messages = list(reversed(newest.all()))
    images = await _images(session, messages) if with_images else {}
    quotes = {
        quote.id: quote
        for quote in await session.scalars(
            select(Message).where(
                Message.id.in_([m.reply_to_id for m in messages if m.reply_to_id])
            )
        )
    }
    found = []
    for message in messages:
        if message.direction == "out":
            text = message.text or f"[{preview(message) or 'Message'}]"
            found.append(ChatMessage("assistant", clean(text, LONGEST_MESSAGE)))
            continue
        pictures = images.get(message.id, ())
        text = _said(message, has_image=bool(pictures))
        if quote := quotes.get(message.reply_to_id):
            text = f'[About the message "{clean(preview(quote) or "", 200)}"] {text}'
        found.append(ChatMessage("user", clean(text, LONGEST_MESSAGE), pictures))
    return found


async def read_history(session: AsyncSession, conversation: Conversation) -> list[ChatMessage]:
    """T1. What the customer wrote is marked as their words."""
    limit = get_settings().ai_history_messages
    return [
        replace(one, text=customer_message(one.text)) if one.role == "user" else one
        for one in await read_chat(session, conversation, limit, with_images=True)
    ]


async def agent_input(
    session: AsyncSession,
    workspace: Workspace,
    controls: Controls,
    history: list[ChatMessage],
    *,
    now: datetime,
    draft: bool = False,
    **chat: Any,
) -> tuple[AgentInput, ToolContext]:
    """Everything the AI gets for one reply. `chat`: what `PromptFacts` says about this chat."""
    instructions, files = await known_to_the_ai(session, workspace.id)
    prompt = build_prompt(
        PromptFacts(
            agent_name=controls.agent.name,
            business_name=workspace.name,
            sections=controls.agent.sections,
            now=now.astimezone(controls.zone),
            instructions=instructions,
            files=files,
            draft=draft,
            **chat,
        )
    )
    context = ToolContext(workspace.id, workspace.timezone)
    tools = tools_for(context, only_reading=draft)
    return AgentInput(workspace.id, prompt, history, tools), context


async def prepare(
    session: AsyncSession,
    workspace: Workspace,
    controls: Controls,
    conversation: Conversation,
    *,
    now: datetime,
    draft: bool = False,
) -> tuple[AgentInput, ToolContext]:
    """For a real chat with a customer."""
    contact = await session.get_one(Contact, conversation.contact_id)
    handover = await open_handover(session, conversation.id)
    tags = await tags_of(session, [contact.id])
    return await agent_input(
        session,
        workspace,
        controls,
        await read_history(session, conversation),
        now=now,
        draft=draft,
        channel=CHANNEL_NAMES[conversation.channel],
        customer_name=contact.name or contact.profile_name or contact.username,
        customer_fields=await labelled_fields(session, contact),
        tags=[tag.name for tag in tags.get(contact.id, [])],
        handover=OpenHandover(handover.reason, handover.message) if handover else None,
    )
