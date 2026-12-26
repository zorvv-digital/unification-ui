"""Extra details per contact, the same set for the whole business."""

from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_sessionmaker
from app.core.errors import not_found, validation_error
from app.core.schemas import changes
from app.jobs.app import enqueue, job
from app.modules.contacts.models import Contact, ContactField
from app.modules.contacts.schemas import ContactField as ContactFieldOut
from app.modules.contacts.schemas import ContactFieldChange, ContactFields, NewContactField
from app.modules.plans.service import get_limit, register_counter, require_limit


async def _count(session: AsyncSession, workspace_id: UUID) -> int:
    return await session.scalar(
        select(func.count()).where(ContactField.workspace_id == workspace_id)
    )


register_counter("contact_fields", _count)


async def _fields(session: AsyncSession, workspace_id: UUID) -> list[ContactField]:
    rows = await session.scalars(
        select(ContactField)
        .where(ContactField.workspace_id == workspace_id)
        .order_by(ContactField.position)
    )
    return list(rows)


async def list_fields(session: AsyncSession, workspace_id: UUID) -> ContactFields:
    keys = (
        select(func.jsonb_object_keys(Contact.fields).label("id"))
        .where(Contact.workspace_id == workspace_id, Contact.hidden_at.is_(None))
        .subquery()
    )
    filled = await session.execute(select(keys.c.id, func.count()).group_by(keys.c.id))
    counts = {id: count for id, count in filled}
    items = [
        ContactFieldOut(
            id=field.id,
            label=field.label,
            position=field.position,
            contacts_with_value=counts.get(str(field.id), 0),
        )
        for field in await _fields(session, workspace_id)
    ]
    limit = await get_limit(session, workspace_id, "contact_fields")
    return ContactFields(items=items, used=len(items), limit=limit)


async def labelled_fields(session: AsyncSession, contact: Contact) -> dict[str, str]:
    """What is filled in for one contact, with the names that people see."""
    fields = await _fields(session, contact.workspace_id)
    return {
        field.label: contact.fields[str(field.id)]
        for field in fields
        if contact.fields.get(str(field.id))
    }


async def _save(session: AsyncSession, workspace_id: UUID, field_id: UUID) -> ContactFieldOut:
    fields = await list_fields(session, workspace_id)
    await session.commit()
    return next(field for field in fields.items if field.id == field_id)


async def _set_label(session: AsyncSession, field: ContactField, label: str) -> None:
    field.label = label
    session.add(field)
    try:
        await session.flush()
    except IntegrityError as error:
        if "uq_contact_fields_label" not in str(error):
            raise
        raise validation_error({"label": "You already have a field with this name."}) from None


async def add_field(
    session: AsyncSession, workspace_id: UUID, new: NewContactField
) -> ContactFieldOut:
    await require_limit(session, workspace_id, "contact_fields")
    fields = await _fields(session, workspace_id)
    position = fields[-1].position + 1 if fields else 1
    field = ContactField(workspace_id=workspace_id, position=position)
    await _set_label(session, field, new.label)
    return await _save(session, workspace_id, field.id)


async def _find(session: AsyncSession, workspace_id: UUID, field_id: UUID) -> ContactField:
    field = await session.scalar(
        select(ContactField).where(
            ContactField.id == field_id, ContactField.workspace_id == workspace_id
        )
    )
    if field is None:
        raise not_found()
    return field


async def change_field(
    session: AsyncSession, workspace_id: UUID, field_id: UUID, change: ContactFieldChange
) -> ContactFieldOut:
    field = await _find(session, workspace_id, field_id)
    values = changes(change, "label", "position")
    if "label" in values:
        await _set_label(session, field, values["label"])
    if "position" in values:
        others = [other for other in await _fields(session, workspace_id) if other is not field]
        others.insert(max(values["position"] - 1, 0), field)
        for position, other in enumerate(others, start=1):
            other.position = position
        await session.flush()
    return await _save(session, workspace_id, field_id)


async def delete_field(session: AsyncSession, workspace_id: UUID, field_id: UUID) -> None:
    await session.delete(await _find(session, workspace_id, field_id))
    # A job: it may touch thousands of contacts.
    await enqueue(
        session,
        "contacts.remove_field_values",
        workspace_id=str(workspace_id),
        field_id=str(field_id),
    )
    await session.commit()


@job("contacts.remove_field_values", queue="slow")
async def remove_field_values(workspace_id: str, field_id: str) -> None:
    async with get_sessionmaker()() as session:
        await session.execute(
            update(Contact)
            .where(Contact.workspace_id == UUID(workspace_id), Contact.fields.has_key(field_id))
            .values(fields=Contact.fields.op("-")(field_id))
        )
        await session.commit()
