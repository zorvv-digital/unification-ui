"""Reading the inbox: the chat list, one chat, its messages. And small changes to a chat."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import ColumnElement, Row, Select, and_, exists, func, or_, select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.core.errors import not_found
from app.core.paging import cut_page, page_query
from app.core.schemas import CHANNEL_NAMES, Channel, Page
from app.modules.ai.controls import Controls, load_controls
from app.modules.ai.models import Handover
from app.modules.ai.state import ai_state
from app.modules.channels.models import ChannelAccount
from app.modules.contacts.models import Contact
from app.modules.contacts.schemas import Tag
from app.modules.contacts.service import name_or_phone_has, shown_name, shown_phone
from app.modules.identity.access import Access
from app.modules.identity.models import Membership, User
from app.modules.inbox.links import announce, may_see
from app.modules.inbox.models import Attachment, Conversation, ConversationRead, Message
from app.modules.inbox.reply_window import FREE, reply_state
from app.modules.inbox.schemas import Conversation as ConversationOut
from app.modules.inbox.schemas import ConversationContact
from app.modules.inbox.schemas import Message as MessageOut
from app.modules.tagging.links import has_tag, tags_of

_PREVIEWS = {
    "image": "Photo",
    "video": "Video",
    "audio": "Voice message",
    "document": "File",
    "sticker": "Sticker",
    "location": "Location",
}
_ERRORS = {
    "window_closed": "the time to reply has passed.",
    "channel_disconnected": "{channel} is disconnected.",
    "token_invalid": "{channel} is disconnected.",
    "recipient_invalid": "{channel} can't reach this person.",
    "rate_limited": "{channel} gets too many messages right now.",
    "channel_unavailable": "{channel} isn't available right now.",
    "workspace_blocked": "the account is blocked.",
    "unknown": "something went wrong. Check the chat on the phone before you retry.",
}


def preview(message: Message) -> str | None:
    """One line for the chat list and quotes; `None` when there is nothing to show."""
    return message.text or _PREVIEWS.get(message.type)


def error_message(code: str, channel: str) -> str:
    text = _ERRORS.get(code, "{channel} didn't accept the message.")
    return f"Not sent: {text.format(channel=CHANNEL_NAMES[channel])}"


# Chats


def _chats(access: Access) -> Select:
    """All chats that this person may see, with everything a row shows."""
    last_read = (
        select(ConversationRead.last_read_at)
        .where(
            ConversationRead.conversation_id == Conversation.id,
            ConversationRead.user_id == access.user.id,
        )
        .scalar_subquery()
    )
    unread = (
        select(func.count())
        .where(
            Message.conversation_id == Conversation.id,
            Message.direction == "in",
            ~Message.payload.has_key("history"),
            # Someone new doesn't start with thousands of unread messages.
            Message.created_at > func.coalesce(last_read, access.membership.joined_at),
        )
        .scalar_subquery()
    )
    return (
        select(
            Conversation,
            Contact,
            ChannelAccount.status.label("account_status"),
            User.name.label("assignee_name"),
            unread.label("unread"),
            Handover,
        )
        .join(Contact, Conversation.contact_id == Contact.id)
        .join(ChannelAccount, Conversation.channel_account_id == ChannelAccount.id)
        .outerjoin(Membership, Conversation.assigned_to == Membership.id)
        .outerjoin(User, Membership.user_id == User.id)
        .outerjoin(
            Handover,
            and_(Handover.conversation_id == Conversation.id, Handover.resolved_at.is_(None)),
        )
        .where(
            Conversation.workspace_id == access.workspace.id,
            Contact.hidden_at.is_(None),
            may_see(access),
        )
    )


def _chat_out(
    row: Row, access: Access, controls: Controls, tags: dict[UUID, list[Tag]]
) -> ConversationOut:
    chat, contact, account_status, assignee_name, unread, handover = row
    state, until = reply_state(chat.channel, chat.last_inbound_at, datetime.now(UTC))
    return ConversationOut(
        id=chat.id,
        channel=chat.channel,
        channel_status="connected" if account_status == "connected" else "disconnected",
        contact=ConversationContact(
            id=contact.id,
            name=shown_name(contact, access),
            phone=shown_phone(contact.phone_e164, access),
        ),
        last_message=ConversationOut.LastMessage(
            text=chat.last_message_preview,
            direction=chat.last_message_direction,
            at=chat.last_message_at,
        ),
        unread=unread,
        waiting_since=chat.waiting_since,
        assigned_to=ConversationOut.Assignee(id=chat.assigned_to, name=assignee_name)
        if chat.assigned_to
        else None,
        converted=chat.converted_at is not None,
        tags=tags.get(contact.id, []),
        reply=ConversationOut.Reply(state=state, until=until),
        ai=ai_state(controls, chat, connected=account_status == "connected", handover=handover),
    )


def _ai_is_on(controls: Controls) -> ColumnElement[bool]:
    """`ai.effective` as a filter. The gates of the whole business are the same for every chat."""
    open_channels = [
        channel
        for channel in CHANNEL_NAMES
        if controls.gates(channel, connected=True, chat_on=True).closed() is None
    ]
    return and_(
        Conversation.channel.in_(open_channels),
        Conversation.ai_enabled,
        ChannelAccount.status == "connected",
    )


async def list_conversations(
    session: AsyncSession,
    access: Access,
    *,
    channel: Channel | None = None,
    assigned: UUID | None = None,
    unread: bool | None = None,
    waiting: bool | None = None,
    handed_over: bool | None = None,
    ai: Literal["on", "off"] | None = None,
    tag_id: UUID | None = None,
    wa_closed: bool | None = None,
    from_: date | None = None,
    to: date | None = None,
    q: str | None = None,
    cursor: str | None = None,
) -> Page[ConversationOut]:
    query = _chats(access)
    if channel:
        query = query.where(Conversation.channel == channel)
    if assigned:
        query = query.where(Conversation.assigned_to == assigned)
    if unread:
        query = query.where(query.selected_columns.unread > 0)
    if waiting:
        query = query.where(Conversation.waiting_since.is_not(None))
    if handed_over:
        query = query.where(Handover.id.is_not(None))
    controls = await load_controls(session, access.workspace)
    if ai:
        is_on = _ai_is_on(controls)
        query = query.where(is_on if ai == "on" else ~is_on)
    if tag_id:
        query = query.where(has_tag(tag_id))
    if wa_closed:
        query = query.where(
            Conversation.channel == "whatsapp",
            func.coalesce(Conversation.last_inbound_at < datetime.now(UTC) - FREE, True),
        )
    zone = ZoneInfo(access.workspace.timezone)
    if from_:
        query = query.where(Conversation.last_message_at >= datetime.combine(from_, time(), zone))
    if to:
        end = datetime.combine(to + timedelta(days=1), time(), zone)
        query = query.where(Conversation.last_message_at < end)
    if q:
        said = exists().where(
            Message.conversation_id == Conversation.id, Message.text.icontains(q, autoescape=True)
        )
        query = query.where(or_(name_or_phone_has(q, access), said))
    query = page_query(
        query, Conversation.last_message_at, Conversation.id, cursor, newest_first=True
    )
    rows, next_cursor = cut_page(
        (await session.execute(query)).all(), lambda row: (row[0].last_message_at, row[0].id)
    )
    tags = await tags_of(session, [contact.id for _, contact, *_ in rows])
    items = [_chat_out(row, access, controls, tags) for row in rows]
    return Page(items=items, next_cursor=next_cursor)


async def get_conversation(
    session: AsyncSession, access: Access, conversation_id: UUID
) -> ConversationOut:
    row = (
        await session.execute(_chats(access).where(Conversation.id == conversation_id))
    ).one_or_none()
    if row is None:
        raise not_found()
    tags = await tags_of(session, [row[1].id])
    return _chat_out(row, access, await load_controls(session, access.workspace), tags)


async def find_conversation(
    session: AsyncSession, access: Access, conversation_id: UUID, *, lock: bool = False
) -> Conversation:
    """The chat itself, or 404 when it isn't theirs to see. `lock` when it will be changed."""
    query = (
        select(Conversation)
        .join(Contact)
        .where(
            Conversation.id == conversation_id,
            Conversation.workspace_id == access.workspace.id,
            Contact.hidden_at.is_(None),
            may_see(access),
        )
    )
    conversation = await session.scalar(query.with_for_update(of=Conversation) if lock else query)
    if conversation is None:
        raise not_found()
    return conversation


async def mark_read(session: AsyncSession, access: Access, conversation_id: UUID) -> None:
    conversation = await find_conversation(session, access, conversation_id)
    newest = await session.scalar(
        select(func.max(Message.created_at)).where(Message.conversation_id == conversation.id)
    )
    read = insert(ConversationRead).values(
        conversation_id=conversation.id, user_id=access.user.id, last_read_at=newest
    )
    await session.execute(
        read.on_conflict_do_update(
            index_elements=["conversation_id", "user_id"],
            set_={"last_read_at": read.excluded.last_read_at},
        )
    )
    await session.commit()


async def save_change(
    session: AsyncSession, access: Access, conversation: Conversation
) -> ConversationOut:
    await session.commit()
    announce(conversation, "conversation.updated")
    return await get_conversation(session, access, conversation.id)


async def mark_done(
    session: AsyncSession, access: Access, conversation_id: UUID
) -> ConversationOut:
    conversation = await find_conversation(session, access, conversation_id, lock=True)
    conversation.waiting_since = None
    return await save_change(session, access, conversation)


async def set_converted(
    session: AsyncSession, access: Access, conversation_id: UUID, converted: bool
) -> ConversationOut:
    conversation = await find_conversation(session, access, conversation_id, lock=True)
    if converted != (conversation.converted_at is not None):
        conversation.converted_at = datetime.now(UTC) if converted else None
        conversation.converted_by = access.user.id if converted else None
    return await save_change(session, access, conversation)


async def record_typing(session: AsyncSession, access: Access, conversation_id: UUID) -> None:
    conversation = await find_conversation(session, access, conversation_id)
    conversation.last_typing_at = datetime.now(UTC)
    conversation.last_typing_by = access.membership.id
    await session.commit()


# Messages


async def messages_out(
    session: AsyncSession, channel: str, messages: Sequence[Message]
) -> list[MessageOut]:
    ids = [message.id for message in messages]
    files = {
        file.message_id: file
        for file in await session.scalars(select(Attachment).where(Attachment.message_id.in_(ids)))
    }
    quoted = {
        message.id: message
        for message in await session.scalars(
            select(Message).where(Message.id.in_([m.reply_to_id for m in messages]))
        )
    }
    names = await session.execute(
        select(Membership.id, User.name)
        .join(User)
        .where(Membership.id.in_([message.sender_id for message in messages]))
    )
    name_of = {member_id: name for member_id, name in names}

    def out(message: Message) -> MessageOut:
        file = files.get(message.id)
        quote = quoted.get(message.reply_to_id)
        return MessageOut(
            id=message.id,
            conversation_id=message.conversation_id,
            direction=message.direction,
            sender=MessageOut.Sender(
                type=message.sender_type,
                id=message.sender_id,
                name=name_of.get(message.sender_id),
            ),
            type=message.type,
            text=message.text,
            reply_to=MessageOut.Quote(id=quote.id, text=preview(quote)) if quote else None,
            attachment=MessageOut.Attachment(
                name=file.filename,
                mime=file.mime,
                size_bytes=file.size_bytes,
                status=file.status,
                url=get_storage().url(file.storage_key) if file.status == "stored" else None,
            )
            if file
            else None,
            location=message.payload.get("location"),
            status=message.status,
            error=MessageOut.Error(
                code=message.error_code, message=error_message(message.error_code, channel)
            )
            if message.status == "failed"
            else None,
            client_id=message.client_id,
            sent_at=message.sent_at,
        )

    return [out(message) for message in messages]


async def list_messages(
    session: AsyncSession, access: Access, conversation_id: UUID, before: str | None
) -> Page[MessageOut]:
    conversation = await find_conversation(session, access, conversation_id)
    query = select(Message).where(Message.conversation_id == conversation.id)
    query = page_query(query, Message.sent_at, Message.id, before, newest_first=True)
    rows, next_cursor = cut_page(
        (await session.scalars(query)).all(), lambda message: (message.sent_at, message.id)
    )
    items = await messages_out(session, conversation.channel, rows)
    return Page(items=items, next_cursor=next_cursor)


# For other modules


@dataclass(frozen=True)
class PersonActivity:
    """Someone of the team typed or replied."""

    at: datetime
    name: str
    doing: Literal["typing", "replying"]

    def shown(self) -> dict[str, str]:
        return {"name": self.name, "doing": self.doing}


async def newest_reply_of_a_person(
    session: AsyncSession, conversation_id: UUID, *, also_failed: bool = False
) -> PersonActivity | None:
    """In our app or on the phone. One that didn't arrive is no reply."""
    query = select(Message.sent_at, User.name).where(
        Message.conversation_id == conversation_id,
        Message.sender_type.in_(["person", "phone_app"]),
        Message.direction == "out",
    )
    if not also_failed:
        query = query.where(Message.status != "failed")
    row = (
        await session.execute(
            query.outerjoin(Membership, Message.sender_id == Membership.id)
            .outerjoin(User, Membership.user_id == User.id)
            .order_by(Message.sent_at.desc())
            .limit(1)
        )
    ).one_or_none()
    return PersonActivity(row[0], row[1] or "someone on the phone", "replying") if row else None


async def person_activity(
    session: AsyncSession, conversation: Conversation
) -> PersonActivity | None:
    """The newest of both. The AI waits after it."""
    replied = await newest_reply_of_a_person(session, conversation.id, also_failed=True)
    typed_at = conversation.last_typing_at
    if typed_at is None or (replied and replied.at >= typed_at):
        return replied
    name = await session.scalar(
        select(User.name).join(Membership).where(Membership.id == conversation.last_typing_by)
    )
    return PersonActivity(typed_at, name or "someone", "typing")


async def has_newer_message(session: AsyncSession, message: Message) -> bool:
    """Whether the customer wrote again since; a reaction doesn't count. It goes by when a message
    came to us: the platforms' own times are only exact to the second."""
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


async def last_person_activity(
    session: AsyncSession, conversation: Conversation
) -> datetime | None:
    """When someone of the team last typed or replied here."""
    active = await person_activity(session, conversation)
    return active.at if active else None


async def count_unread(session: AsyncSession, workspace_id: UUID) -> int:
    """Chats whose newest customer message nobody on the team has read."""
    newest = (
        select(func.max(Message.created_at))
        .where(
            Message.conversation_id == Conversation.id,
            Message.direction == "in",
            ~Message.payload.has_key("history"),
        )
        .correlate(Conversation)
        .scalar_subquery()
    )
    read = exists().where(
        ConversationRead.conversation_id == Conversation.id,
        ConversationRead.last_read_at >= newest,
    )
    return await session.scalar(
        select(func.count())
        .select_from(Conversation)
        .join(Contact)
        .where(
            Conversation.workspace_id == workspace_id,
            newest.is_not(None),
            Contact.hidden_at.is_(None),
            ~read,
        )
    )


async def count_conversions(
    session: AsyncSession, workspace_id: UUID, start: datetime, end: datetime
) -> int:
    """`start` included, `end` not."""
    return await session.scalar(
        select(func.count()).where(
            Conversation.workspace_id == workspace_id,
            Conversation.converted_at >= start,
            Conversation.converted_at < end,
        )
    )


async def count_ai_replies(
    session: AsyncSession, workspace_id: UUID, start: datetime, end: datetime
) -> int:
    return await session.scalar(
        select(func.count()).where(
            Message.workspace_id == workspace_id,
            Message.sender_type == "ai",
            Message.sent_at >= start,
            Message.sent_at < end,
        )
    )
