from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.core.db import Session
from app.core.schemas import ERRORS, Page
from app.modules.identity.access import Access, allowed_to
from app.modules.playground import chat, reports, versions
from app.modules.playground.schemas import (
    AgentUpdate,
    AgentVersion,
    NewPlaygroundMessage,
    NewReport,
    PlaygroundMessage,
    SaveVersion,
)

router = APIRouter(
    prefix="/api/v1/workspaces/{wid}/playground", tags=["playground"], responses=ERRORS
)

AgentEditor = Annotated[Access, Depends(allowed_to("agent.edit"))]


@router.get("/messages")
async def list_playground_messages(
    session: Session, member: AgentEditor, cursor: str | None = None
) -> Page[PlaygroundMessage]:
    """The person's own chat with the agent. Newest first, 50 per page."""
    return await chat.list_messages(session, member, cursor)


@router.post("/messages")
async def ask_agent(
    session: Session, member: AgentEditor, body: NewPlaygroundMessage
) -> PlaygroundMessage:
    """The agent's answer; it can take some seconds. `502 agent_failed`: nothing was kept."""
    return await chat.ask(session, member, body.text)


@router.delete("/messages", status_code=204)
async def new_playground_chat(session: Session, member: AgentEditor) -> None:
    """ "New chat": the person's own messages are gone, the versions stay."""
    await chat.new_chat(session, member)


@router.post("/messages/{reply_id}/report")
async def report_reply(
    session: Session, member: AgentEditor, reply_id: UUID, body: NewReport
) -> AgentUpdate:
    """The builder changes the live agent at once. `changed_sections` empty: nothing changed, and
    `summary` says why. It can take some seconds. `502 builder_failed`: nothing changed."""
    return await reports.report(session, member, reply_id, body.feedback)


@router.get("/versions")
async def list_versions(
    session: Session, member: AgentEditor, cursor: str | None = None
) -> Page[AgentVersion]:
    """Newest first, 50 per page."""
    return await versions.list_versions(session, member, cursor)


@router.post("/versions/{version_id}/save")
async def save_version(
    session: Session, member: AgentEditor, version_id: UUID, body: SaveVersion
) -> AgentVersion:
    """It is never deleted by itself. Again with another name: the new name counts."""
    return await versions.save_version(session, member, version_id, body.name)


@router.post("/versions/{version_id}/revert")
async def revert_version(session: Session, member: AgentEditor, version_id: UUID) -> AgentVersion:
    """The new version, with the old text. The live AI uses it at once."""
    return await versions.revert(session, member, version_id)
