"""Every change of the agent is a version (T2), so it can always be undone."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.core.errors import not_found
from app.core.paging import cut_page, page_query
from app.core.schemas import Page
from app.jobs.app import job
from app.modules.ai.models import Agent
from app.modules.ai.prompt_texts import BASE_SECTIONS
from app.modules.identity.access import Access
from app.modules.identity.models import User, Workspace
from app.modules.playground.models import AgentVersion
from app.modules.playground.schemas import AgentVersion as VersionOut


async def start_agent(session: AsyncSession, workspace: Workspace) -> None:
    """A new business has an agent from the start, with our own sections. Part of the caller's
    transaction. The AI itself stays off until the admin switches it on."""
    first = AgentVersion(
        workspace_id=workspace.id,
        number=1,
        sections=BASE_SECTIONS,
        summary="The first version",
        created_by=workspace.owner_id,
    )
    session.add(first)
    await session.flush()
    session.add(
        Agent(
            workspace_id=workspace.id,
            name=get_settings().ai_agent_name,
            sections=first.sections,
            current_version_id=first.id,
        )
    )


async def lock_agent(session: AsyncSession, workspace_id: UUID) -> Agent:
    """Until the commit nobody else can change the agent."""
    return await session.get_one(Agent, workspace_id, with_for_update=True, populate_existing=True)


async def add_version(
    session: AsyncSession, agent: Agent, sections: dict[str, str], summary: str, user_id: UUID
) -> AgentVersion:
    """The new sections are live after the commit. The caller locked the agent."""
    newest = await session.scalar(
        select(func.max(AgentVersion.number)).where(AgentVersion.workspace_id == agent.workspace_id)
    )
    version = AgentVersion(
        workspace_id=agent.workspace_id,
        number=newest + 1,
        sections=sections,
        summary=summary,
        created_by=user_id,
    )
    session.add(version)
    await session.flush()
    agent.sections, agent.current_version_id = version.sections, version.id
    return version


async def _out(session: AsyncSession, version: AgentVersion) -> VersionOut:
    current = await session.scalar(
        select(Agent.current_version_id).where(Agent.workspace_id == version.workspace_id)
    )
    return _shown(version, await session.get_one(User, version.created_by), current)


def _shown(version: AgentVersion, by: User, current: UUID) -> VersionOut:
    return VersionOut(
        id=version.id,
        number=version.number,
        summary=version.summary,
        name=version.name,
        saved=version.saved,
        current=version.id == current,
        created_by=VersionOut.Author(id=by.id, name=by.name),
        created_at=version.created_at,
    )


async def list_versions(
    session: AsyncSession, access: Access, cursor: str | None
) -> Page[VersionOut]:
    query = (
        select(AgentVersion, User, Agent.current_version_id)
        .join(User, AgentVersion.created_by == User.id)
        .join(Agent, Agent.workspace_id == AgentVersion.workspace_id)
        .where(AgentVersion.workspace_id == access.workspace.id)
    )
    query = page_query(query, AgentVersion.number, AgentVersion.id, cursor, newest_first=True)
    rows, next_cursor = cut_page(
        (await session.execute(query)).all(), lambda row: (row[0].number, row[0].id)
    )
    return Page(items=[_shown(*row) for row in rows], next_cursor=next_cursor)


async def _find(session: AsyncSession, access: Access, version_id: UUID) -> AgentVersion:
    version = await session.scalar(
        select(AgentVersion).where(
            AgentVersion.id == version_id, AgentVersion.workspace_id == access.workspace.id
        )
    )
    if version is None:
        raise not_found()
    return version


async def save_version(
    session: AsyncSession, access: Access, version_id: UUID, name: str | None
) -> VersionOut:
    version = await _find(session, access, version_id)
    version.saved = True
    version.name = name or version.name
    await session.commit()
    return await _out(session, version)


async def revert(session: AsyncSession, access: Access, version_id: UUID) -> VersionOut:
    """The old text becomes a new version, so going back can be undone too."""
    old = await _find(session, access, version_id)
    agent = await lock_agent(session, access.workspace.id)
    version = await add_version(
        session, agent, old.sections, f"Back to version {old.number}", access.user.id
    )
    await session.commit()
    return await _out(session, version)


@job("playground.cleanup", queue="slow", cron="45 3 * * *", timezone="Asia/Dubai")
async def cleanup() -> None:
    old = datetime.now(UTC) - timedelta(days=get_settings().agent_version_keep_days)
    current = select(Agent.current_version_id)
    async with get_sessionmaker()() as session:
        await session.execute(
            delete(AgentVersion).where(
                AgentVersion.created_at < old,
                AgentVersion.saved.is_(False),
                AgentVersion.id.not_in(current),
            )
        )
        await session.commit()
