"""Step 1 and 2 of the reply rule: a customer wrote."""

import random
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.jobs.app import enqueue
from app.modules.ai.controls import load_controls
from app.modules.ai.models import AiRun
from app.modules.ai.rule import reply_at
from app.modules.channels.models import ChannelAccount
from app.modules.identity.models import Workspace
from app.modules.inbox.models import Conversation, Message
from app.modules.inbox.service import person_activity


def person_wait() -> timedelta:
    return timedelta(minutes=get_settings().ai_person_wait_minutes)


async def on_customer_message(
    session: AsyncSession, conversation: Conversation, message: Message
) -> None:
    """Part of the caller's transaction. A closed gate means: this message never gets an AI reply,
    also not when the gate opens later."""
    if message.type == "reaction":
        return  # a thumbs-up asks nothing
    workspace = await session.get_one(Workspace, conversation.workspace_id)
    account = await session.get_one(ChannelAccount, conversation.channel_account_id)
    controls = await load_controls(session, workspace)
    closed = controls.gates(
        conversation.channel,
        connected=account.status == "connected",
        chat_on=conversation.ai_enabled,
    ).closed()
    session.add(
        AiRun(
            workspace_id=workspace.id,
            conversation_id=conversation.id,
            message_id=message.id,
            status="not_replied" if closed else "waiting",
            reason=closed,
        )
    )
    conversation.ai_reason, conversation.ai_reason_detail = closed, None
    if closed:
        return
    settings = controls.settings
    active = await person_activity(session, conversation)
    run_at = reply_at(
        message.sent_at,
        timedelta(seconds=random.uniform(settings.delay_min_s, settings.delay_max_s)),
        timedelta(seconds=settings.human_first_s),
        active.at if active else None,
        person_wait(),
    )
    if active and run_at == active.at + person_wait() > datetime.now(UTC):
        conversation.ai_reason, conversation.ai_reason_detail = "person_active", active.shown()
    await enqueue(session, "ai.reply", run_at=run_at, message_id=str(message.id))
