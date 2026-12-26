from uuid import UUID

from fastapi import APIRouter

from app.core.db import Session
from app.core.schemas import ERRORS
from app.modules.contacts.schemas import Contact
from app.modules.identity.access import Member, Owner
from app.modules.tagging import service
from app.modules.tagging.schemas import (
    AddedTag,
    ManagedTag,
    NewTag,
    TagChange,
    TaggingSettings,
    Tags,
)

router = APIRouter(prefix="/api/v1/workspaces/{wid}", tags=["tags"], responses=ERRORS)


@router.get("/tags")
async def list_tags(session: Session, member: Member) -> Tags:
    """All of them, by name."""
    return await service.list_tags(session, member.workspace)


@router.post("/tags", status_code=201)
async def add_tag(session: Session, owner: Owner, body: NewTag) -> ManagedTag:
    return await service.add_tag(session, owner.workspace, body)


@router.patch("/tags/{tag_id}")
async def change_tag(session: Session, owner: Owner, tag_id: UUID, body: TagChange) -> ManagedTag:
    return await service.change_tag(session, owner.workspace, tag_id, body)


@router.delete("/tags/{tag_id}", status_code=204)
async def delete_tag(session: Session, owner: Owner, tag_id: UUID) -> None:
    """Also removes it from every contact."""
    await service.delete_tag(session, owner.workspace, tag_id)


@router.patch("/settings/tagging")
async def change_tagging(session: Session, owner: Owner, body: TaggingSettings) -> TaggingSettings:
    """ "AI adds tags automatically". The team can always tag by hand."""
    return await service.switch_auto_tagging(session, owner.workspace, body.auto_tagging)


@router.post("/contacts/{contact_id}/tags")
async def tag_contact(
    session: Session, member: Member, contact_id: UUID, body: AddedTag
) -> Contact:
    return await service.tag_contact(session, member, contact_id, body.tag_id)


@router.delete("/contacts/{contact_id}/tags/{tag_id}")
async def untag_contact(
    session: Session, member: Member, contact_id: UUID, tag_id: UUID
) -> Contact:
    """The AI doesn't add it to this contact again."""
    return await service.untag_contact(session, member, contact_id, tag_id)
