"""A person plays a customer. The agent answers with its live prompt and knowledge; nothing leaves
the app. Switches and active hours don't count here: people try the AI before they switch it on."""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import Select, and_, delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.adapters.registry import get_agent_runtime, get_storage
from app.core.config import get_settings
from app.core.errors import ApiError
from app.core.paging import cut_page, page_query
from app.core.schemas import Page
from app.modules.ai.controls import load_controls
from app.modules.ai.handover_reasons import SHOWN
from app.modules.ai.history import agent_input
from app.modules.ai.jobs import LONGEST_REPLY, MOST_MESSAGES
from app.modules.ai.models import Agent
from app.modules.ai.prompt import OpenHandover, customer_message, fit
from app.modules.ai.service import agent_not_ready
from app.modules.identity.access import Access
from app.modules.plans.service import record_usage
from app.modules.playground.models import AgentVersion, PlaygroundMessage
from app.modules.playground.schemas import AgentUpdate, UsedVersion
from app.modules.playground.schemas import PlaygroundMessage as MessageOut
from app.ports.llm import ChatMessage, LlmError

Before = aliased(AgentVersion)

CHANNEL = "WhatsApp"
"""The prompt names one, and here is none."""


def own_chat(access: Access) -> Select[tuple[PlaygroundMessage]]:
    """V1: each person has their own."""
    return select(PlaygroundMessage).where(
        PlaygroundMessage.workspace_id == access.workspace.id,
        PlaygroundMessage.user_id == access.user.id,
    )


def used_version(version: AgentVersion | None) -> UsedVersion | None:
    return UsedVersion(id=version.id, number=version.number) if version else None


def _out(
    message: PlaygroundMessage, version: AgentVersion | None, undo_version_id: UUID | None = None
) -> MessageOut:
    content = message.content
    handover = content.get("handover")
    return MessageOut(
        id=message.id,
        role=message.role,
        texts=content["texts"],
        files=[
            MessageOut.FileCard(
                name=file["filename"],
                mime=file["mime"],
                url=get_storage().url(file["storage_key"]),
            )
            for file in content.get("files", [])
        ],
        handover=MessageOut.HandoverCard(
            reason_text=SHOWN.get(handover["reason"], handover["reason"]), **handover
        )
        if handover
        else None,
        version=used_version(version) if message.role == "agent" else None,
        update=AgentUpdate(
            summary=content["texts"][0],
            changed_sections=content["changed_sections"],
            version=used_version(version),
            undo_version_id=undo_version_id,
        )
        if message.role == "builder"
        else None,
        created_at=message.created_at,
    )


async def list_messages(
    session: AsyncSession, access: Access, cursor: str | None
) -> Page[MessageOut]:
    query = (
        own_chat(access)
        .add_columns(AgentVersion, Before.id)
        .outerjoin(AgentVersion, PlaygroundMessage.version_id == AgentVersion.id)
        .outerjoin(Agent, Agent.current_version_id == AgentVersion.id)
        # Only for the live version: undoing an older change would also undo the ones after it.
        .outerjoin(
            Before,
            and_(
                Agent.workspace_id.is_not(None),
                Before.workspace_id == AgentVersion.workspace_id,
                Before.number == AgentVersion.number - 1,
            ),
        )
    )
    query = page_query(
        query, PlaygroundMessage.created_at, PlaygroundMessage.id, cursor, newest_first=True
    )
    rows, next_cursor = cut_page(
        (await session.execute(query)).all(), lambda row: (row[0].created_at, row[0].id)
    )
    return Page(items=[_out(*row) for row in rows], next_cursor=next_cursor)


async def new_chat(session: AsyncSession, access: Access) -> None:
    await session.execute(
        delete(PlaygroundMessage).where(
            PlaygroundMessage.workspace_id == access.workspace.id,
            PlaygroundMessage.user_id == access.user.id,
        )
    )
    await session.commit()


async def talk(
    session: AsyncSession, access: Access, until: datetime | None = None
) -> Sequence[PlaygroundMessage]:
    """What the agent remembers: like in a real chat, the last messages, oldest first."""
    query = own_chat(access).where(PlaygroundMessage.role.in_(["customer", "agent"]))
    if until:
        query = query.where(PlaygroundMessage.created_at <= until)
    newest = await session.scalars(
        query.order_by(PlaygroundMessage.created_at.desc()).limit(
            get_settings().ai_history_messages
        )
    )
    return list(reversed(newest.all()))


def _as_the_agent_reads_it(messages: Sequence[PlaygroundMessage]) -> list[ChatMessage]:
    found = []
    for message in messages:
        for text in message.content["texts"]:
            if message.role == "customer":
                found.append(ChatMessage("user", customer_message(text)))
            else:
                found.append(ChatMessage("assistant", text))
        found += [ChatMessage("assistant", "[File]") for _ in message.content.get("files", [])]
    return found


def _open_handover(messages: Sequence[PlaygroundMessage]) -> OpenHandover | None:
    """It stays open until "New chat", as nobody resolves it here."""
    for message in reversed(messages):
        if handover := message.content.get("handover"):
            return OpenHandover(**handover)
    return None


async def ask(session: AsyncSession, access: Access, text: str) -> MessageOut:
    """The answer of the agent. When it fails nothing is kept, so the person can send it again."""
    asked_at = datetime.now(UTC)
    controls = await load_controls(session, access.workspace)
    if not controls.agent_ready:
        raise agent_not_ready()
    before = await talk(session, access)
    agent, context = await agent_input(
        session,
        access.workspace,
        controls,
        [*_as_the_agent_reads_it(before), ChatMessage("user", customer_message(text))],
        now=asked_at,
        channel=CHANNEL,
        handover=_open_handover(before),
    )
    mine = {"workspace_id": access.workspace.id, "user_id": access.user.id}
    version_id = controls.agent.current_version_id
    await session.commit()  # gives the connection back while the AI is writing
    try:
        result = await get_agent_runtime().run(agent)
    except LlmError as error:
        raise ApiError(502, "agent_failed", "The AI couldn't answer. Try again.") from error
    # Held until the commit: the cleanup may delete it as soon as it isn't the live one.
    version = await session.get(
        AgentVersion, version_id, with_for_update={"read": True, "key_share": True}
    )
    answer = PlaygroundMessage(
        **mine,
        id=uuid4(),
        role="agent",
        content={
            "texts": [fit(one, LONGEST_REPLY) for one in result.messages[:MOST_MESSAGES]],
            "files": [
                {"storage_key": f.storage_key, "mime": f.mime, "filename": f.filename}
                for f in context.files
            ],
            "handover": {"reason": context.handover.reason, "message": context.handover.message}
            if context.handover
            else None,
        },
        version_id=version.id if version else None,
        created_at=datetime.now(UTC),
    )
    question = PlaygroundMessage(
        **mine, role="customer", content={"texts": [text]}, created_at=asked_at
    )
    session.add_all([question, answer])
    await record_usage(
        session,
        mine["workspace_id"],
        "playground",
        f"{result.model.provider}/{result.model.name}",
        result.tokens.read,
        result.tokens.written,
        answer.id,
        f"playground:{answer.id}",
    )
    await session.commit()
    return _out(answer, version)
