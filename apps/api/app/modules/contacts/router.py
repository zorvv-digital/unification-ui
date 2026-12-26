from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response

from app.core.db import Session
from app.core.schemas import ERRORS, Channel, Page
from app.modules.contacts import fields, service
from app.modules.contacts.schemas import (
    Contact,
    ContactChange,
    ContactField,
    ContactFieldChange,
    ContactFields,
    NewContact,
    NewContactField,
)
from app.modules.identity.access import Access, Member, Owner, allowed_to

router = APIRouter(prefix="/api/v1/workspaces/{wid}", tags=["contacts"], responses=ERRORS)

SearchText = Annotated[str | None, Query(description="Part of the name or phone number")]
CSV = {200: {"content": {"text/csv": {"schema": {"type": "string"}}}, "description": "CSV file"}}


@router.get("/contacts")
async def list_contacts(
    session: Session,
    member: Member,
    q: SearchText = None,
    channel: Channel | None = None,
    tag_id: UUID | None = None,
    cursor: str | None = None,
) -> Page[Contact]:
    """Newest message first, 50 per page."""
    return await service.list_contacts(session, member, q, channel, tag_id, cursor)


@router.post("/contacts", status_code=201)
async def add_contact(
    session: Session,
    member: Annotated[Access, Depends(allowed_to("chats.reply"))],
    body: NewContact,
) -> Contact:
    """WhatsApp only. `409 contact_exists` holds the `contact_id` of the existing one."""
    return await service.add_contact(session, member, body)


@router.get("/contacts/export.csv", response_class=Response, responses=CSV)
async def export_contacts(
    session: Session,
    member: Annotated[Access, Depends(allowed_to("contacts.export"))],
    q: SearchText = None,
    channel: Channel | None = None,
    tag_id: UUID | None = None,
) -> Response:
    """Same filters as the list."""
    text = await service.export_contacts(session, member, q, channel, tag_id)
    return Response(text, media_type="text/csv")


@router.get("/contacts/{contact_id}")
async def get_contact(session: Session, member: Member, contact_id: UUID) -> Contact:
    return await service.get_contact(session, member, contact_id)


@router.patch("/contacts/{contact_id}")
async def change_contact(
    session: Session, member: Member, contact_id: UUID, body: ContactChange
) -> Contact:
    return await service.change_contact(session, member, contact_id, body)


@router.delete("/contacts/{contact_id}", status_code=204)
async def delete_contact(
    session: Session,
    member: Annotated[Access, Depends(allowed_to("contacts.delete"))],
    contact_id: UUID,
) -> None:
    """Hides the contact and the chat; both come back when the customer writes again."""
    await service.delete_contact(session, member, contact_id)


@router.get("/contact-fields")
async def list_contact_fields(session: Session, member: Member) -> ContactFields:
    return await fields.list_fields(session, member.workspace.id)


@router.post("/contact-fields", status_code=201)
async def add_contact_field(session: Session, owner: Owner, body: NewContactField) -> ContactField:
    return await fields.add_field(session, owner.workspace.id, body)


@router.patch("/contact-fields/{field_id}")
async def change_contact_field(
    session: Session, owner: Owner, field_id: UUID, body: ContactFieldChange
) -> ContactField:
    """`position` starts at 1; the others move over."""
    return await fields.change_field(session, owner.workspace.id, field_id, body)


@router.delete("/contact-fields/{field_id}", status_code=204)
async def delete_contact_field(session: Session, owner: Owner, field_id: UUID) -> None:
    """Also removes its value from every contact."""
    await fields.delete_field(session, owner.workspace.id, field_id)
