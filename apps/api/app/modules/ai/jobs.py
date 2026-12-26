"""Step 3 and 4 of the reply rule, and what happens when the AI can't answer.

Every wait is a job with a time. Why: a restart loses nothing.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from time import monotonic
from uuid import UUID

from sqlalchemy import Select, delete, func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_agent_runtime, get_speech_to_text, get_storage
from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.core.files import new_key
from app.jobs.app import enqueue, job
from app.modules.ai.arrival import person_wait
from app.modules.ai.controls import Controls, load_controls
from app.modules.ai.handover import save_handover, tell_the_team
from app.modules.ai.history import prepare
from app.modules.ai.hours import away_is_due, away_message, is_active, next_start, shown_time
from app.modules.ai.models import AiDebugLog, AiRun, AiSettings
from app.modules.ai.prompt import fit
from app.modules.ai.rule import Decision, Moment, Stop, Wait, decide
from app.modules.ai.tools import FileToSend, ToolContext
from app.modules.channels.models import ChannelAccount
from app.modules.contacts.models import Contact
from app.modules.identity.models import Workspace
from app.modules.inbox.links import announce
from app.modules.inbox.models import Attachment, Conversation, Message
from app.modules.inbox.reply_window import reply_state
from app.modules.inbox.schemas import NewMessage
from app.modules.inbox.sending import NewFile, lock_chat, send_all
from app.modules.inbox.service import newest_reply_of_a_person, person_activity
from app.modules.plans.service import record_usage
from app.ports.agent_runtime import AgentInput, AgentResult

LONGEST_REPLY = 300
MOST_MESSAGES = 2
FILE_WAIT = timedelta(seconds=5)
LONGEST_FILE_WAIT = timedelta(minutes=5)


@dataclass
class Case:
    """One customer message that the AI may answer."""

    message: Message
    conversation: Conversation
    run: AiRun
    workspace: Workspace
    controls: Controls
    connected: bool


async def _load(session: AsyncSession, message_id: str, *, lock: bool = False) -> Case | None:
    message = await session.get(Message, UUID(message_id))
    if message is None:
        return None  # the customer's data was deleted
    conversation = await session.get_one(Conversation, message.conversation_id)
    if lock:
        await lock_chat(session, conversation)
    workspace = await session.get_one(Workspace, message.workspace_id)
    account = await session.get_one(ChannelAccount, message.channel_account_id)
    return Case(
        message=message,
        conversation=conversation,
        run=await session.scalar(select(AiRun).where(AiRun.message_id == message.id)),
        workspace=workspace,
        controls=await load_controls(session, workspace),
        connected=account.status == "connected",
    )


async def _newer_message(session: AsyncSession, message: Message) -> bool:
    """One that came to us later. The platforms' own times are only exact to the second."""
    return bool(
        await session.scalar(
            select(Message.id)
            .where(
                Message.conversation_id == message.conversation_id,
                Message.direction == "in",
                Message.type != "reaction",
                ~Message.payload.has_key("history"),
                tuple_(Message.created_at, Message.id) > (message.created_at, message.id),
            )
            .limit(1)
        )
    )


async def _decide(session: AsyncSession, case: Case, *, sending: bool = False) -> Decision:
    now = datetime.now(UTC)
    chat, controls = case.conversation, case.controls
    replied = await newest_reply_of_a_person(session, chat.id)
    active = await person_activity(session, chat)
    hours = controls.hours
    window, _ = reply_state(chat.channel, chat.last_inbound_at, now)
    return decide(
        Moment(
            now=now,
            gates=controls.gates(chat.channel, connected=case.connected, chat_on=chat.ai_enabled),
            newer_message=await _newer_message(session, case.message),
            person_replied=replied is not None and replied.at > case.message.sent_at,
            person_active_at=active.at if active else None,
            person_wait=person_wait(),
            in_active_hours=not hours or is_active(hours, now, controls.zone),
            window_open=window == "open",
            unheard_voice=case.message.type == "audio"
            and not case.message.payload.get("transcript"),
        ),
        sending=sending,
    )


async def _stop(session: AsyncSession, case: Case, reason: str) -> None:
    """No reply. The team sees why, unless a newer message takes over."""
    case.run.status, case.run.reason = "not_replied", reason
    if reason == "superseded":
        await session.commit()
        return
    chat, controls = case.conversation, case.controls
    detail = None
    if reason == "human_replied":
        detail = {"name": (await newest_reply_of_a_person(session, chat.id)).name}
    elif reason == "outside_active_hours":
        now = datetime.now(UTC)
        starts = next_start(controls.hours, now, controls.zone)
        detail = {"time": shown_time(starts, now)}
    chat.ai_reason, chat.ai_reason_detail = reason, detail
    await session.commit()
    announce(chat, "conversation.updated")
    if reason == "outside_active_hours":
        await _send_away_message(session, case)


async def _send_away_message(session: AsyncSession, case: Case) -> None:
    chat, controls = case.conversation, case.controls
    now = datetime.now(UTC)
    window, _ = reply_state(chat.channel, chat.last_inbound_at, now)
    if window != "open" or not away_is_due(controls.hours, chat.away_sent_at, now, controls.zone):
        return
    text = away_message(
        controls.settings.away_text,
        controls.settings.away_says_ai,
        next_start(controls.hours, now, controls.zone),
        now,
    )
    chat.away_sent_at = now
    message = NewMessage(type="text", text=text, client_id=f"away:{case.message.id}")
    # Not "ai": it is no answer, so the customer still waits and it doesn't count as an AI reply.
    await send_all(session, chat, [message], "system")


async def _wait(session: AsyncSession, case: Case, until: datetime, *, person: bool) -> None:
    case.run.status = "waiting"
    if person:
        active = await person_activity(session, case.conversation)
        case.conversation.ai_reason = "person_active"
        case.conversation.ai_reason_detail = active.shown() if active else None
    await enqueue(session, "ai.reply", run_at=until, message_id=str(case.message.id))
    await session.commit()
    announce(case.conversation, "conversation.updated")


async def _file_is_loading(session: AsyncSession, message: Message) -> bool:
    """Its picture or voice is still on the way from the platform."""
    if datetime.now(UTC) - message.created_at > LONGEST_FILE_WAIT:
        return False
    return bool(
        await session.scalar(
            select(Attachment.id)
            .join(Message, Attachment.message_id == Message.id)
            .where(
                Message.conversation_id == message.conversation_id,
                Message.direction == "in",
                Message.created_at > message.created_at - LONGEST_FILE_WAIT,
                Attachment.status == "pending",
            )
            .limit(1)
        )
    )


async def _hear(session: AsyncSession, message: Message) -> None:
    """Writes down what a voice note says, once."""
    file = await session.scalar(
        select(Attachment).where(Attachment.message_id == message.id, Attachment.status == "stored")
    )
    if file is None or message.payload.get("transcript"):
        return
    text = await get_speech_to_text().transcribe(
        await get_storage().read(file.storage_key), file.mime
    )
    if text and text.strip():
        message.payload = {**message.payload, "transcript": text.strip()}
        await session.commit()


async def _reply_failed(message_id: str) -> None:
    """After the last try. The customer gets nothing; the team must answer."""
    async with get_sessionmaker()() as session:
        case = await _load(session, message_id, lock=True)
        if case is None or case.run.status == "replied":
            return
        decision = await _decide(session, case, sending=True)
        if isinstance(decision, Stop) and decision.reason in ("superseded", "human_replied"):
            return await _stop(session, case, decision.reason)
        case.run.status, case.run.reason = "failed", "llm_failed"
        case.conversation.ai_failed_at = datetime.now(UTC)
        await session.commit()
        announce(case.conversation, "conversation.updated")


@job("ai.reply", queue="ai", on_failed=_reply_failed)
async def reply(message_id: str) -> None:
    async with get_sessionmaker()() as session:
        case = await _load(session, message_id)
        if case is None or case.run.status == "replied":
            return
        if await _file_is_loading(session, case.message):
            return await _wait(session, case, datetime.now(UTC) + FILE_WAIT, person=False)
        if case.message.type == "audio" and case.controls.settings.enabled:
            await _hear(session, case.message)
        decision = await _decide(session, case)
        if isinstance(decision, Wait):
            return await _wait(session, case, decision.until, person=True)
        if isinstance(decision, Stop):
            return await _stop(session, case, decision.reason)
        now = datetime.now(UTC)
        agent, context = await prepare(
            session, case.workspace, case.controls, case.conversation, now=now
        )
        run_id = case.run.id
        case.run.status = "running"
        await session.commit()  # and gives the connection back while the AI is writing

    started = monotonic()
    try:
        result = await get_agent_runtime().run(agent)
    except Exception as error:
        await _keep_debug_log(run_id, agent, error=type(error).__name__)
        raise
    latency = round((monotonic() - started) * 1000)
    await _keep_debug_log(run_id, agent, result=result, ms=latency)
    files = [await _copy(case.workspace.id, file) for file in context.files]
    chat = None
    try:
        chat = await _send(message_id, result, context, files, latency)
    finally:
        if chat is None:
            for file in files:
                await get_storage().delete(file.storage_key)
    if chat and context.handover:
        await tell_the_team(chat, context.handover)


async def _copy(workspace_id: UUID, file: FileToSend) -> NewFile:
    """The chat gets its own copy. Why: deleting the file, or this customer, leaves the other."""
    data = await get_storage().read(file.storage_key)
    key = new_key(workspace_id, file.mime)
    await get_storage().save(key, data, file.mime)
    return NewFile(storage_key=key, mime=file.mime, size_bytes=len(data), filename=file.filename)


async def _send(
    message_id: str,
    result: AgentResult,
    context: ToolContext,
    files: Sequence[NewFile],
    latency_ms: int,
) -> Conversation | None:
    """Step 4. The chat is locked, so nobody can reply between the check and the reply. Gives the
    chat, or `None` when the reply was dropped."""
    async with get_sessionmaker()() as session:
        case = await _load(session, message_id, lock=True)
        if case is None:
            return None
        run, chat = case.run, case.conversation
        run.provider, run.model = result.model.provider, result.model.name
        run.tokens_in, run.tokens_out = result.tokens.read, result.tokens.written
        run.latency_ms = latency_ms
        decision = await _decide(session, case, sending=True)
        if isinstance(decision, Wait):
            await _wait(session, case, decision.until, person=True)
            return None
        if isinstance(decision, Stop):
            await _stop(session, case, decision.reason)
            return None

        run.status, run.reason = "replied", None
        chat.ai_reason = chat.ai_reason_detail = None
        if context.handover:
            await save_handover(session, chat, context.handover)
        await record_usage(
            session,
            case.workspace.id,
            "ai_reply",
            f"{result.model.provider}/{result.model.name}",
            result.tokens.read,
            result.tokens.written,
            run.id,
            f"ai_reply:{message_id}",
        )
        texts = [fit(text, LONGEST_REPLY) for text in result.messages[:MOST_MESSAGES]]
        messages = [
            NewMessage(type="text", text=text, client_id=f"ai:{message_id}:{number}")
            for number, text in enumerate(texts)
        ]
        await send_all(session, chat, messages, "ai", files=files)
    return chat


# The debug log: only for our developers


async def _keep_debug_log(
    run_id: UUID,
    agent: AgentInput,
    *,
    result: AgentResult | None = None,
    ms: int | None = None,
    error: str | None = None,
) -> None:
    if not get_settings().ai_debug_log:
        return
    payload = {
        "prompt": agent.prompt,
        "messages": [
            {"role": one.role, "text": one.text, "images": len(one.images)}
            for one in agent.messages
        ],
        "tools": [tool.name for tool in agent.tools],
        "calls": [
            {"name": call.name, "arguments": call.arguments, "result": call.result}
            for call in (result.calls if result else [])
        ],
        "reply": result.messages if result else None,
        "ms": ms,
        "error": error,
    }
    async with get_sessionmaker()() as session:
        session.add(AiDebugLog(run_id=run_id, payload=payload))
        await session.commit()


@job("ai.cleanup_debug_log", queue="slow", cron="30 3 * * *", timezone="Asia/Dubai")
async def cleanup_debug_log() -> None:
    old = datetime.now(UTC) - timedelta(days=get_settings().ai_debug_keep_days)
    async with get_sessionmaker()() as session:
        await session.execute(delete(AiDebugLog).where(AiDebugLog.created_at < old))
        await session.commit()


# Retry


def _failed_chats(workspace_id: UUID) -> Select[tuple[Conversation]]:
    """The ones that the team can see: not of a contact that they deleted."""
    return (
        select(Conversation)
        .join(Contact)
        .where(
            Conversation.workspace_id == workspace_id,
            Conversation.ai_failed_at.is_not(None),
            Contact.hidden_at.is_(None),
        )
    )


@job("ai.retry_failed", queue="slow")
async def retry_failed(workspace_id: str) -> None:
    """The newest message of every chat that the AI couldn't answer, spread over time. Why: the AI
    provider and Meta both limit how much we may do per minute."""
    async with get_sessionmaker()() as session:
        settings = await session.get(AiSettings, UUID(workspace_id))
        per_minute = (settings and settings.retry_per_minute) or get_settings().ai_retry_per_minute
        chats = await session.scalars(
            _failed_chats(UUID(workspace_id)).order_by(Conversation.ai_failed_at, Conversation.id)
        )
        now, turn = datetime.now(UTC), 0
        for chat in chats:
            run = await session.scalar(
                select(AiRun)
                .join(Message, AiRun.message_id == Message.id)
                .where(AiRun.conversation_id == chat.id)
                .order_by(Message.created_at.desc(), Message.id.desc())
                .limit(1)
                .with_for_update(of=AiRun)
            )
            if run is None or run.status in ("waiting", "running"):
                continue  # Retry was pressed twice, or a new message is already being answered
            run.status, run.reason = "waiting", None
            await enqueue(
                session,
                "ai.reply",
                run_at=now + turn * timedelta(minutes=1) / per_minute,
                message_id=str(run.message_id),
            )
            turn += 1
        await session.commit()


async def count_failed(session: AsyncSession, workspace_id: UUID) -> int:
    chats = _failed_chats(workspace_id).subquery()
    return await session.scalar(select(func.count()).select_from(chats))
