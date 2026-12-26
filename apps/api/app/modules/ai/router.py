from uuid import UUID

from fastapi import APIRouter

from app.core.db import Session
from app.core.schemas import ERRORS, Channel
from app.modules.ai import service
from app.modules.ai.schemas import (
    AiControls,
    AiControlsChange,
    AiFailures,
    ReplyDraft,
    Switch,
)
from app.modules.identity.access import Member, Owner
from app.modules.inbox.router import Replier
from app.modules.inbox.schemas import Conversation

router = APIRouter(prefix="/api/v1/workspaces/{wid}", tags=["ai"], responses=ERRORS)


@router.get("/ai-controls")
async def get_ai_controls(session: Session, member: Member) -> AiControls:
    return await service.get_controls(session, member)


@router.patch("/ai-controls")
async def change_ai_controls(session: Session, owner: Owner, body: AiControlsChange) -> AiControls:
    """`409 agent_not_ready` when it is switched on without an agent."""
    return await service.change_controls(session, owner, body)


@router.put("/ai-controls/platforms/{platform}")
async def switch_platform_ai(
    session: Session, owner: Owner, platform: Channel, body: Switch
) -> AiControls:
    return await service.switch_platform(session, owner, platform, body.enabled)


@router.put("/conversations/{conversation_id}/ai")
async def switch_chat_ai(
    session: Session, member: Member, conversation_id: UUID, body: Switch
) -> Conversation:
    """`409 claim_required` for a salesperson when the chat is nobody's."""
    return await service.switch_chat(session, member, conversation_id, body.enabled)


@router.post("/conversations/{conversation_id}/ai-draft")
async def draft_reply(session: Session, member: Replier, conversation_id: UUID) -> ReplyDraft:
    """A text for the write box. We never send it: the person does. It can take some seconds."""
    return await service.draft_reply(session, member, conversation_id)


@router.post("/conversations/{conversation_id}/handover/resolve")
async def resolve_handover(
    session: Session, member: Replier, conversation_id: UUID
) -> Conversation:
    return await service.resolve_handover(session, member, conversation_id)


@router.get("/ai-failures")
async def get_ai_failures(session: Session, owner: Owner) -> AiFailures:
    return await service.get_failures(session, owner)


@router.post("/ai-failures/retry", status_code=202)
async def retry_ai_failures(session: Session, owner: Owner) -> AiFailures:
    """The AI answers these chats one by one."""
    return await service.retry_failures(session, owner)
