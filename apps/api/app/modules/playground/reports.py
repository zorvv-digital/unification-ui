"""Report: a person says what was wrong with a reply, and the builder changes the agent."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError, not_found
from app.modules.ai.models import Agent
from app.modules.identity.access import Access
from app.modules.knowledge.service import known_to_the_ai
from app.modules.plans.service import record_usage
from app.modules.playground.builder import BuilderFailed, Complaint, Improvement, improve
from app.modules.playground.chat import own_chat, talk, used_version
from app.modules.playground.models import AgentVersion, PlaygroundMessage
from app.modules.playground.schemas import AgentUpdate
from app.modules.playground.versions import add_version, lock_agent


async def _complaint(
    session: AsyncSession, access: Access, reply_id: UUID, feedback: str
) -> Complaint:
    reply = await session.scalar(
        own_chat(access).where(PlaygroundMessage.id == reply_id, PlaygroundMessage.role == "agent")
    )
    if reply is None:
        raise not_found()
    return Complaint(
        chat=[
            ("Customer" if message.role == "customer" else "AI", text)
            for message in await talk(session, access, until=reply.created_at)
            for text in message.content["texts"]
        ],
        reply="\n".join(reply.content["texts"]),
        feedback=feedback,
    )


async def _change_agent(
    session: AsyncSession, access: Access, complaint: Complaint
) -> tuple[Improvement, UUID, AgentVersion | None]:
    """Not committed yet. Gives what the builder did, the version before and the new one."""
    workspace_id = access.workspace.id
    while True:
        agent = await session.get_one(Agent, workspace_id, populate_existing=True)
        before, sections = agent.current_version_id, agent.sections
        instructions, files = await known_to_the_ai(session, workspace_id)
        names = [name for name, _ in instructions] + [file.name for file in files]
        await session.commit()  # gives the connection back while the builder is writing
        done = await improve(workspace_id, sections, names, complaint)
        if not done.changed:
            return done, before, None
        agent = await lock_agent(session, workspace_id)
        if agent.current_version_id == before:
            version = await add_version(
                session, agent, sections | done.changed, done.summary, access.user.id
            )
            return done, before, version
        # Someone else changed the agent meanwhile. Their change stays: once more on the newest.
        await session.commit()


async def report(
    session: AsyncSession, access: Access, reply_id: UUID, feedback: str
) -> AgentUpdate:
    asked_at = datetime.now(UTC)
    complaint = await _complaint(session, access, reply_id, feedback)
    try:
        done, before, version = await _change_agent(session, access, complaint)
    except BuilderFailed as error:
        raise ApiError(
            502, "builder_failed", "Couldn't update the AI. Nothing was changed. Try again."
        ) from error
    mine = {"workspace_id": access.workspace.id, "user_id": access.user.id}
    said = PlaygroundMessage(
        **mine,
        role="report",
        content={"texts": [feedback], "reply_id": str(reply_id)},
        created_at=asked_at,
    )
    answer = PlaygroundMessage(
        **mine,
        id=uuid4(),
        role="builder",
        content={"texts": [done.summary], "changed_sections": list(done.changed)},
        version_id=version.id if version else None,
        created_at=datetime.now(UTC),
    )
    session.add_all([said, answer])
    await record_usage(
        session,
        access.workspace.id,
        "playground",
        f"{done.model.provider}/{done.model.name}",
        done.tokens.read,
        done.tokens.written,
        answer.id,
        f"playground:{answer.id}",
    )
    await session.commit()
    return AgentUpdate(
        summary=done.summary,
        changed_sections=list(done.changed),
        version=used_version(version),
        undo_version_id=before if version else None,
    )
