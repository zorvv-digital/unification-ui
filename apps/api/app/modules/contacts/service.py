import csv
from collections.abc import Sequence
from datetime import datetime
from io import StringIO
from uuid import UUID
from zoneinfo import ZoneInfo

import phonenumbers
from sqlalchemy import ColumnElement, Select, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import ApiError, not_found, validation_error
from app.core.paging import cut_page, page_query
from app.core.schemas import Channel, Page, changes
from app.modules.channels.models import ChannelAccount
from app.modules.contacts.models import Contact, ContactConsentEvent, ContactField
from app.modules.contacts.schemas import Contact as ContactOut
from app.modules.contacts.schemas import ContactChange, NewContact, Tag
from app.modules.identity.access import Access
from app.modules.inbox.links import contact_changed, conversations_of
from app.modules.tagging.links import has_tag, tags_of
from app.ports.channel import Recipient


def read_phone(text: str) -> str:
    """`0501234567` is read as a number of the UAE."""
    try:
        number = phonenumbers.parse(text, "AE")
        if phonenumbers.is_valid_number(number):
            return phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)
    except phonenumbers.NumberParseException:
        pass
    raise validation_error({"phone": "Enter a valid number, for example 050 123 4567."})


def shown_phone(phone: str | None, access: Access) -> str | None:
    """R4: the only place that decides who sees a phone number."""
    if phone is None or access.can("contacts.view_phone"):
        return phone
    return phone[:4] + "•" * (len(phone) - 6) + phone[-2:]


def shown_name(contact: Contact, access: Access) -> str:
    """Every screen shows the same name; never an empty row."""
    return (
        contact.name
        or contact.profile_name
        or contact.username
        or shown_phone(contact.phone_e164, access)
        or "Unknown"
    )


def name_or_phone_has(q: str, access: Access) -> ColumnElement[bool]:
    columns = [Contact.name, Contact.profile_name, Contact.username]
    found = [column.icontains(q, autoescape=True) for column in columns]
    digits = "".join(sign for sign in q if sign.isdigit())
    if access.can("contacts.view_phone") and digits and not any(sign.isalpha() for sign in q):
        # The stored number has no spaces and no 0 in front.
        found.append(Contact.phone_e164.contains(digits.lstrip("0")))
    return or_(*found)


def _out(
    contact: Contact, access: Access, conversation_id: UUID | None, tags: list[Tag]
) -> ContactOut:
    return ContactOut(
        id=contact.id,
        channel=contact.channel,
        name=shown_name(contact, access),
        phone=shown_phone(contact.phone_e164, access),
        birthday=contact.birthday,
        agreed_to_offers=contact.agreed_to_offers,
        tags=tags,
        fields=contact.fields,
        last_message_at=contact.last_message_at,
        conversation_id=conversation_id,
    )


def _filtered(
    access: Access,
    q: str | None = None,
    channel: Channel | None = None,
    tag_id: UUID | None = None,
) -> Select[tuple[Contact]]:
    query = select(Contact).where(
        Contact.workspace_id == access.workspace.id, Contact.hidden_at.is_(None)
    )
    if q:
        query = query.where(name_or_phone_has(q, access))
    if channel:
        query = query.where(Contact.channel == channel)
    if tag_id:
        query = query.where(has_tag(tag_id))
    return query


async def list_contacts(
    session: AsyncSession,
    access: Access,
    q: str | None,
    channel: Channel | None,
    tag_id: UUID | None,
    cursor: str | None,
) -> Page[ContactOut]:
    query = page_query(
        _filtered(access, q, channel, tag_id),
        Contact.newest_at,
        Contact.id,
        cursor,
        newest_first=True,
    )
    rows, next_cursor = cut_page(
        (await session.scalars(query)).all(), lambda contact: (contact.newest_at, contact.id)
    )
    ids = [contact.id for contact in rows]
    chats, tags = await conversations_of(session, access, ids), await tags_of(session, ids)
    items = [
        _out(contact, access, chats.get(contact.id), tags.get(contact.id, [])) for contact in rows
    ]
    return Page(items=items, next_cursor=next_cursor)


async def find_contact(
    session: AsyncSession, access: Access, contact_id: UUID, *, lock: bool = False
) -> Contact:
    query = _filtered(access).where(Contact.id == contact_id)
    contact = await session.scalar(query.with_for_update() if lock else query)
    if contact is None:
        raise not_found()
    return contact


async def _with_chat(session: AsyncSession, access: Access, contact: Contact) -> ContactOut:
    chats = await conversations_of(session, access, [contact.id])
    tags = await tags_of(session, [contact.id])
    return _out(contact, access, chats.get(contact.id), tags.get(contact.id, []))


async def get_contact(session: AsyncSession, access: Access, contact_id: UUID) -> ContactOut:
    return await _with_chat(session, access, await find_contact(session, access, contact_id))


def _set_consent(
    session: AsyncSession, contact: Contact, agreed: bool, source: str, user_id: UUID | None
) -> None:
    if contact.agreed_to_offers == agreed:
        return
    contact.agreed_to_offers = agreed
    session.add(
        ContactConsentEvent(
            workspace_id=contact.workspace_id,
            contact_id=contact.id,
            agreed=agreed,
            source=source,
            user_id=user_id,
        )
    )


async def add_contact(session: AsyncSession, access: Access, new: NewContact) -> ContactOut:
    phone = read_phone(new.phone)
    workspace_id = access.workspace.id
    # `wa_id` is the number without "+". Its unique index stops two people adding it at once.
    added = await session.scalar(
        insert(Contact)
        .values(
            workspace_id=workspace_id,
            channel="whatsapp",
            wa_id=phone[1:],
            phone_e164=phone,
            name=new.name,
            source="manual",
        )
        .on_conflict_do_nothing()
        .returning(Contact.id)
    )
    if added:
        contact = await session.get_one(Contact, added)
    else:
        contact = await session.scalar(
            select(Contact)
            .where(Contact.workspace_id == workspace_id, Contact.wa_id == phone[1:])
            .with_for_update()
        )
        if contact.hidden_at is None:
            raise ApiError(
                409,
                "contact_exists",
                f"This number is already saved as {shown_name(contact, access)}.",
                contact_id=str(contact.id),
            )
        contact.name = new.name
        _show(contact)
    if new.agreed_to_offers:
        _set_consent(session, contact, True, "new_contact", access.user.id)
    await session.commit()
    await contact_changed(session, contact.id)
    return await _with_chat(session, access, contact)


async def change_contact(
    session: AsyncSession, access: Access, contact_id: UUID, change: ContactChange
) -> ContactOut:
    # Locked, so two people filling in different fields don't undo each other.
    contact = await find_contact(session, access, contact_id, lock=True)
    values = changes(change, "name", "fields", "agreed_to_offers")
    if "agreed_to_offers" in values:
        if contact.channel != "whatsapp":
            raise validation_error(
                {"agreed_to_offers": "Only WhatsApp contacts can agree to offers."}
            )
        _set_consent(session, contact, values["agreed_to_offers"], "person", access.user.id)
    if "fields" in values:
        await _change_fields(session, contact, values["fields"])
    for name in values.keys() & {"name", "birthday"}:
        setattr(contact, name, values[name])
    await session.commit()
    await contact_changed(session, contact.id)
    return await _with_chat(session, access, contact)


async def _change_fields(
    session: AsyncSession, contact: Contact, values: dict[UUID, str | None]
) -> None:
    known = await session.scalars(
        select(ContactField.id).where(ContactField.workspace_id == contact.workspace_id)
    )
    if values.keys() - set(known):
        raise validation_error({"fields": "This field doesn't exist any more."})
    merged = contact.fields | {str(id): value for id, value in values.items()}
    contact.fields = {id: value for id, value in merged.items() if value}


async def delete_contact(session: AsyncSession, access: Access, contact_id: UUID) -> None:
    contact = await find_contact(session, access, contact_id)
    contact.hidden_at = func.now()
    contact.hidden_by = access.user.id
    await session.commit()
    await contact_changed(session, contact.id)


def _show(contact: Contact) -> None:
    contact.hidden_at = contact.hidden_by = None


def _cell(value: str) -> str:
    """A customer chooses their own name: "=…" must not run as a formula in Excel."""
    return f"'{value}" if value.startswith(("=", "+", "-", "@")) else value


async def export_contacts(
    session: AsyncSession,
    access: Access,
    q: str | None,
    channel: Channel | None,
    tag_id: UUID | None,
) -> str:
    fields: Sequence[ContactField] = (
        await session.scalars(
            select(ContactField)
            .where(ContactField.workspace_id == access.workspace.id)
            .order_by(ContactField.position)
        )
    ).all()
    query = _filtered(access, q, channel, tag_id).order_by(Contact.newest_at.desc())
    zone = ZoneInfo(access.workspace.timezone)
    file = StringIO("\ufeff")  # tells Excel that it's UTF-8, for Arabic names
    file.seek(0, 2)
    writer = csv.writer(file)
    columns = ["name", "channel", "phone", "tags", "last_message"]
    writer.writerow([*columns, *(_cell(field.label) for field in fields)])
    tags = await tags_of(session, _filtered(access, q, channel, tag_id))
    for contact in await session.scalars(query):
        last = contact.last_message_at
        writer.writerow(
            [
                _cell(shown_name(contact, access)),
                contact.channel,
                shown_phone(contact.phone_e164, access),
                _cell(", ".join(tag.name for tag in tags.get(contact.id, []))),
                last and last.astimezone(zone).strftime("%Y-%m-%d %H:%M"),
                *(_cell(contact.fields.get(str(field.id), "")) for field in fields),
            ]
        )
    return file.getvalue()


# For other modules


def _is(
    account: ChannelAccount, customer: Recipient
) -> tuple[list[ColumnElement[bool]], str | None]:
    """How to recognise this customer, the surest way first, and their phone."""
    if account.type != "whatsapp":
        same = (Contact.channel_account_id == account.id) & (
            Contact.external_id == customer.external_id
        )
        return [same], None
    phone = customer.phone or (f"+{customer.wa_id}" if customer.wa_id else None)
    known = {
        Contact.bsuid: customer.bsuid,
        Contact.wa_id: customer.wa_id,
        Contact.phone_e164: phone,
    }
    return [column == value for column, value in known.items() if value], phone


async def resolve_contact(
    session: AsyncSession,
    account: ChannelAccount,
    customer: Recipient,
    at: datetime,
    *,
    from_customer: bool = True,
) -> Contact:
    """The contact of a message sent at `at`: found or made, and locked until the commit.

    When the customer wrote it, a deleted contact is visible again.
    """
    ways, phone = _is(account, customer)
    find = select(Contact).where(
        Contact.workspace_id == account.workspace_id,
        Contact.channel == account.type,
        or_(*ways),
    )
    # After an insert that lost against a parallel first message, the other one's row is found.
    find = find.order_by(*(way.desc().nulls_last() for way in ways)).with_for_update()
    contacts = (await session.scalars(find)).all()
    if not contacts:
        await session.execute(
            insert(Contact)
            .values(
                workspace_id=account.workspace_id,
                channel=account.type,
                channel_account_id=None if account.type == "whatsapp" else account.id,
                external_id=customer.external_id,
                bsuid=customer.bsuid,
                wa_id=customer.wa_id,
                phone_e164=phone,
                source="inbound",
            )
            .on_conflict_do_nothing()
        )
        contacts = (await session.scalars(find)).all()
    contact = contacts[0]
    if len(contacts) == 1:  # else the missing id belongs to the other contact
        contact.bsuid = contact.bsuid or customer.bsuid
        contact.wa_id = contact.wa_id or customer.wa_id
        contact.phone_e164 = contact.phone_e164 or phone
    contact.profile_name = customer.name or contact.profile_name
    contact.username = customer.username or contact.username
    touch(contact, at)
    if from_customer:
        contact.first_inbound_at = min(contact.first_inbound_at or at, at)
        _show(contact)
    return contact


async def is_nameless(session: AsyncSession, account: ChannelAccount, customer: Recipient) -> bool:
    """Instagram and Messenger send only an id with a message."""
    known = await session.scalar(
        select(Contact.id).where(
            *_is(account, customer)[0],
            func.coalesce(Contact.profile_name, Contact.username).is_not(None),
        )
    )
    return known is None


async def save_from_phonebook(
    session: AsyncSession, account: ChannelAccount, customer: Recipient
) -> None:
    """A contact saved in the phone app. What the team wrote here is never changed."""
    ways, phone = _is(account, customer)
    await session.execute(
        insert(Contact)
        .values(
            workspace_id=account.workspace_id,
            channel="whatsapp",
            bsuid=customer.bsuid,
            wa_id=customer.wa_id,
            phone_e164=phone,
            source="phonebook",
        )
        .on_conflict_do_nothing()
    )
    found = await session.scalars(
        select(Contact)
        .where(
            Contact.workspace_id == account.workspace_id,
            Contact.channel == "whatsapp",
            or_(*ways),
        )
        .with_for_update()
    )
    for contact in found:
        contact.name = contact.name or customer.name
        contact.username = customer.username or contact.username
    await session.commit()


async def find_for_deletion(
    session: AsyncSession, workspace_id: UUID, contact_id: UUID
) -> Contact | None:
    """Also a hidden one."""
    return await session.scalar(
        select(Contact).where(Contact.id == contact_id, Contact.workspace_id == workspace_id)
    )


async def lock(session: AsyncSession, contact: Contact) -> None:
    """Until the commit no message can arrive for this contact."""
    await session.refresh(contact, with_for_update=True)


async def delete_for_good(session: AsyncSession, contact: Contact) -> None:
    """After the chats. The proof of what they agreed to goes too. In the caller's transaction."""
    await session.delete(contact)


def touch(contact: Contact, at: datetime) -> None:
    """A message from or to this contact. Old, imported ones never move it back."""
    contact.last_message_at = max(contact.last_message_at or at, at)


async def on_customer_text(session: AsyncSession, contact: Contact, text: str) -> None:
    if text.strip().lower() in get_settings().opt_out_words:
        _set_consent(session, contact, False, "stop", None)


async def count_new_leads(
    session: AsyncSession, workspace_id: UUID, start: datetime, end: datetime
) -> int:
    """People who wrote for the first time. `start` included, `end` not."""
    return await session.scalar(
        select(func.count())
        .select_from(Contact)
        .where(
            Contact.workspace_id == workspace_id,
            Contact.first_inbound_at >= start,
            Contact.first_inbound_at < end,
        )
    )
