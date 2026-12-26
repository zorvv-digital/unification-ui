"""What people do with the AI: its settings, the switch of a chat, Resolve and drafts."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_agent_runtime
from app.core.errors import ApiError, validation_error
from app.core.schemas import Channel, changes
from app.jobs.app import enqueue
from app.modules.ai.controls import Controls, defaults, load_controls
from app.modules.ai.history import prepare
from app.modules.ai.jobs import LONGEST_REPLY, MOST_MESSAGES, count_failed
from app.modules.ai.models import Agent, AiPlatformSwitch, AiSettings, Handover
from app.modules.ai.prompt import fit
from app.modules.ai.prompt_texts import BASE_SECTIONS
from app.modules.ai.schemas import (
    AiControls,
    AiControlsChange,
    AiFailures,
    PlatformSwitches,
    ReplyDraft,
)
from app.modules.identity.access import Access
from app.modules.identity.models import Membership, User
from app.modules.inbox.schemas import Conversation as ConversationOut
from app.modules.inbox.sending import check_may_send
from app.modules.inbox.service import find_conversation, save_change
from app.modules.plans.service import record_usage
from app.ports.llm import LlmError
from app.realtime.hub import publish


def _agent_not_ready() -> ApiError:
    return ApiError(409, "agent_not_ready", "Set up your agent in the Playground first.")


# Settings


def _controls_out(controls: Controls) -> AiControls:
    settings = controls.settings
    return AiControls(
        enabled=settings.enabled,
        platforms=PlatformSwitches(
            **{name: name not in controls.platforms_off for name in PlatformSwitches.model_fields}
        ),
        delay_min_s=settings.delay_min_s,
        delay_max_s=settings.delay_max_s,
        human_first_s=settings.human_first_s,
        hours_enabled=settings.hours_enabled,
        hours=settings.hours,
        away_text=settings.away_text,
        away_says_ai=settings.away_says_ai,
    )


async def get_controls(session: AsyncSession, access: Access) -> AiControls:
    return _controls_out(await load_controls(session, access.workspace))


async def _save_controls(session: AsyncSession, access: Access) -> AiControls:
    await session.commit()
    publish(access.workspace.id, "ai_controls.updated", {})  # every chat shows them
    return await get_controls(session, access)


async def _own_settings(session: AsyncSession, workspace_id: UUID) -> AiSettings:
    """The row of this business, locked. Made at the first change."""
    first = defaults(workspace_id)
    values = {column.key: getattr(first, column.key) for column in AiSettings.__table__.columns}
    await session.execute(insert(AiSettings).values(**values).on_conflict_do_nothing())
    return await session.get_one(
        AiSettings, workspace_id, with_for_update=True, populate_existing=True
    )


async def change_controls(
    session: AsyncSession, access: Access, body: AiControlsChange
) -> AiControls:
    values = changes(body, *AiControlsChange.model_fields)
    settings = await _own_settings(session, access.workspace.id)
    turns_on = values.get("enabled") and not settings.enabled
    if turns_on and not (await load_controls(session, access.workspace)).agent_ready:
        raise _agent_not_ready()
    for name, value in values.items():
        setattr(settings, name, value)
    if settings.delay_max_s < settings.delay_min_s:
        raise validation_error({"delay_max_s": "This can't be shorter than the first number."})
    if settings.hours_enabled and not settings.hours:
        raise validation_error({"hours": "Add at least one time range, or turn active hours off."})
    return await _save_controls(session, access)


async def switch_platform(
    session: AsyncSession, access: Access, platform: Channel, enabled: bool
) -> AiControls:
    row = insert(AiPlatformSwitch).values(
        workspace_id=access.workspace.id, platform=platform, enabled=enabled
    )
    await session.execute(
        row.on_conflict_do_update(
            index_elements=["workspace_id", "platform"], set_={"enabled": row.excluded.enabled}
        )
    )
    return await _save_controls(session, access)


# One chat


async def switch_chat(
    session: AsyncSession, access: Access, conversation_id: UUID, enabled: bool
) -> ConversationOut:
    """Only for who has the chat, and the admin. Why: nobody changes it behind their back."""
    conversation = await find_conversation(session, access, conversation_id, lock=True)
    if not access.is_owner and conversation.assigned_to != access.membership.id:
        if conversation.assigned_to is None:
            raise ApiError(409, "claim_required", "Claim this chat to change AI.")
        name = await session.scalar(
            select(User.name).join(Membership).where(Membership.id == conversation.assigned_to)
        )
        raise ApiError(403, "forbidden", f"Only {name} or an admin can change AI here.")
    conversation.ai_enabled = enabled
    return await save_change(session, access, conversation)


async def resolve_handover(
    session: AsyncSession, access: Access, conversation_id: UUID
) -> ConversationOut:
    """Only ends the handover: the switches stay as they are."""
    conversation = await find_conversation(session, access, conversation_id, lock=True)
    await session.execute(
        update(Handover)
        .where(Handover.conversation_id == conversation.id, Handover.resolved_at.is_(None))
        .values(resolved_at=datetime.now(UTC), resolved_by=access.user.id)
    )
    return await save_change(session, access, conversation)


async def draft_reply(session: AsyncSession, access: Access, conversation_id: UUID) -> ReplyDraft:
    """Works while the AI is off: a person asked for it, and a person sends it."""
    conversation = await find_conversation(session, access, conversation_id)
    # Like a reply of the AI: whether Meta counts a draft as written by hand is still open.
    await check_may_send(session, conversation, "ai", access)
    controls = await load_controls(session, access.workspace)
    if not controls.agent_ready:
        raise _agent_not_ready()
    agent, _ = await prepare(
        session, access.workspace, controls, conversation, now=datetime.now(UTC), draft=True
    )
    workspace_id = access.workspace.id
    await session.commit()  # gives the connection back while the AI is writing
    try:
        result = await get_agent_runtime().run(agent)
    except LlmError as error:
        raise ApiError(502, "draft_failed", "Couldn't write a draft. Try again.") from error
    await record_usage(
        session,
        workspace_id,
        "reply_draft",
        f"{result.model.provider}/{result.model.name}",
        result.tokens.read,
        result.tokens.written,
        conversation_id,
        f"reply_draft:{uuid4()}",
    )
    await session.commit()
    return ReplyDraft(
        text="\n".join(fit(text, LONGEST_REPLY) for text in result.messages[:MOST_MESSAGES])
    )


# Chats that the AI couldn't answer


async def get_failures(session: AsyncSession, access: Access) -> AiFailures:
    return AiFailures(count=await count_failed(session, access.workspace.id))


async def retry_failures(session: AsyncSession, access: Access) -> AiFailures:
    count = await count_failed(session, access.workspace.id)
    if count:
        await enqueue(session, "ai.retry_failed", workspace_id=str(access.workspace.id))
        await session.commit()
    return AiFailures(count=count)


async def add_test_agent(session: AsyncSession, workspace_id: UUID) -> None:
    """Development: the agent that the playground will make later. Again: nothing changes."""
    agent = {"name": "Noor", "sections": BASE_SECTIONS}
    row = insert(Agent).values(workspace_id=workspace_id, **agent)
    await session.execute(row.on_conflict_do_nothing())
    await session.commit()


# For the overview


async def count_handovers(
    session: AsyncSession, workspace_id: UUID, start: datetime, end: datetime
) -> int:
    """`start` included, `end` not."""
    return await session.scalar(
        select(func.count()).where(
            Handover.workspace_id == workspace_id,
            Handover.created_at >= start,
            Handover.created_at < end,
        )
    )


async def count_open_handovers(session: AsyncSession, workspace_id: UUID) -> int:
    return await session.scalar(
        select(func.count()).where(
            Handover.workspace_id == workspace_id, Handover.resolved_at.is_(None)
        )
    )
