from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.core.schemas import ERRORS, Channel, Page
from app.modules.contacts import examples
from app.modules.contacts.schemas import (
    Contact,
    ContactChange,
    ContactField,
    ContactFieldChange,
    ContactFields,
    NewContact,
    NewContactField,
)

router = APIRouter(prefix="/api/v1/workspaces/{wid}", tags=["contacts"], responses=ERRORS)

SearchText = Annotated[str | None, Query(description="Part of the name or phone number")]
CSV = {200: {"content": {"text/csv": {"schema": {"type": "string"}}}, "description": "CSV file"}}


@router.get("/contacts")
async def list_contacts(
    wid: UUID, q: SearchText = None, channel: Channel | None = None, cursor: str | None = None
) -> Page[Contact]:
    """Newest message first, 50 per page."""
    items = [c for c in examples.CONTACTS if channel in (None, c.channel)]
    return Page(items=[c for c in items if (q or "").lower() in c.name.lower()], next_cursor=None)


@router.post("/contacts", status_code=201)
async def add_contact(wid: UUID, body: NewContact) -> Contact:
    """WhatsApp only. `409 contact_exists` holds the `contact_id` of the existing one."""
    return examples.CONTACTS[3].model_copy(update=body.model_dump())


@router.get("/contacts/export.csv", response_class=Response, responses=CSV)
async def export_contacts(
    wid: UUID, q: SearchText = None, channel: Channel | None = None
) -> Response:
    """Same filters as the list."""
    return Response("name,channel,phone\nSara,whatsapp,+971500000001\n", media_type="text/csv")


@router.get("/contacts/{contact_id}")
async def get_contact(wid: UUID, contact_id: UUID) -> Contact:
    return next((c for c in examples.CONTACTS if c.id == contact_id), examples.CONTACTS[0])


@router.patch("/contacts/{contact_id}")
async def change_contact(wid: UUID, contact_id: UUID, body: ContactChange) -> Contact:
    contact = await get_contact(wid, contact_id)
    return contact.model_copy(update=body.model_dump(exclude_unset=True, exclude={"fields"}))


@router.delete("/contacts/{contact_id}", status_code=204)
async def delete_contact(wid: UUID, contact_id: UUID) -> None:
    """Hides the contact and the chat; both come back when the customer writes again."""


@router.get("/contact-fields")
async def list_contact_fields(wid: UUID) -> ContactFields:
    return ContactFields(items=examples.FIELDS, used=len(examples.FIELDS), limit=10)


@router.post("/contact-fields", status_code=201)
async def add_contact_field(wid: UUID, body: NewContactField) -> ContactField:
    return examples.FIELDS[0].model_copy(update={"label": body.label, "contacts_with_value": 0})


@router.patch("/contact-fields/{field_id}")
async def change_contact_field(wid: UUID, field_id: UUID, body: ContactFieldChange) -> ContactField:
    return examples.FIELDS[0].model_copy(update=body.model_dump(exclude_unset=True))


@router.delete("/contact-fields/{field_id}", status_code=204)
async def delete_contact_field(wid: UUID, field_id: UUID) -> None:
    """Also removes its value from every contact."""
