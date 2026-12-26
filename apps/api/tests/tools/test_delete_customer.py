"""Scenarios of channels/data-deletion for the script."""

from uuid import UUID, uuid4

import httpx
import pytest
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.core.db import Base
from app.modules.ai.models import AiDebugLog, AiRun, Handover
from app.modules.channels.models import WebhookEvent
from app.modules.contacts.models import Contact
from app.modules.inbox.models import Attachment
from app.tools.delete_customer import delete_customer
from tests.chats import customer, leaves, only_chat, reply
from tests.meta import PretendMeta, connected, deliver, sample
from tests.people import Person

PDF = b"%PDF-1.7 "


async def everything(session: AsyncSession) -> dict[str, list[str]]:
    await session.rollback()
    found = {}
    for table in Base.metadata.sorted_tables:
        rows = await session.execute(text(f'SELECT to_jsonb(t) FROM "{table.name}" t'))
        kept = [{k: v for k, v in row[0].items() if k != "last_active_at"} for row in rows]
        found[table.name] = sorted(map(str, kept))
    return found


async def full_chat(owner: Person, wid: str, name: str, session: AsyncSession) -> str:
    """A customer with a chat, a file, a quote, a note and a consent. Gives the contact id."""
    base = f"/workspaces/{wid}"
    await (await customer(wid, name=name)).writes(f"Hi from {name}")
    contact_id = str(
        await session.scalar(
            select(Contact.id).where(
                Contact.profile_name == name, Contact.workspace_id == UUID(wid)
            )
        )
    )
    contact = (await owner.get(f"{base}/contacts/{contact_id}")).json()
    chat = f"{base}/conversations/{contact['conversation_id']}"
    [message] = (await owner.get(f"{chat}/messages")).json()["items"]
    upload = (await owner.post(f"{base}/uploads", files={"file": ("a.pdf", PDF)})).json()
    more = {"type": "document", "upload_id": upload["upload_id"], "reply_to_id": message["id"]}
    await leaves(await reply(owner, wid, contact["conversation_id"], "Here", **more))
    await owner.post(f"{chat}/notes", {"text": "Nice"})
    await owner.post(f"{chat}/read")
    await owner.patch(f"{base}/contacts/{contact_id}", {"agreed_to_offers": True})
    run = await session.scalar(
        select(AiRun).where(AiRun.conversation_id == UUID(contact["conversation_id"]))
    )
    about = {"workspace_id": UUID(wid), "conversation_id": run.conversation_id}
    session.add(Handover(**about, reason="other", message=f"{name} asks"))
    session.add(AiDebugLog(run_id=run.id, payload={"prompt": name}))
    await session.commit()
    return contact_id


async def test_deleted(omar: Person, a: str, bilal: Person, b: str, session: AsyncSession) -> None:
    await full_chat(omar, a, "Khalid", session)
    await full_chat(bilal, b, "Sara", session)  # the same person, at another business
    before = await everything(session)
    sara = await full_chat(omar, a, "Sara", session)
    key = await session.scalar(
        select(Attachment.storage_key).order_by(Attachment.created_at.desc()).limit(1)
    )
    assert await get_storage().read(key) == PDF
    questions = []

    def confirm(question: str) -> str:
        questions.append(question)
        return "DELETE"

    assert await delete_customer(UUID(a), UUID(sara), confirm)
    assert len(questions) == 1
    after = await everything(session)
    # Only the deliveries of the other business may be fewer: they name the same person.
    del before["webhook_events"], after["webhook_events"]
    assert after == before
    with pytest.raises(FileNotFoundError):
        await get_storage().read(key)


@pytest.mark.parametrize("answer", ["", "no", "yes", "delete"])
async def test_not_confirmed(omar: Person, a: str, session: AsyncSession, answer: str) -> None:
    sara = await full_chat(omar, a, "Sara", session)
    before = await everything(session)
    assert not await delete_customer(UUID(a), UUID(sara), lambda _: answer)
    assert await everything(session) == before


async def test_a_contact_of_another_business(
    omar: Person, a: str, bilal: Person, b: str, session: AsyncSession
) -> None:
    sara = await full_chat(bilal, b, "Sara", session)
    before = await everything(session)
    for contact_id in (UUID(sara), uuid4()):
        with pytest.raises(SystemExit):
            await delete_customer(UUID(a), contact_id, lambda _: "DELETE")
    assert await everything(session) == before


async def test_stored_webhooks_go_too(
    meta: PretendMeta, client: httpx.AsyncClient, omar: Person, a: str, session: AsyncSession
) -> None:
    await connected(a, "whatsapp", "1099")
    await deliver(client, sample("whatsapp_text"))
    other = sample("whatsapp_text")
    value = other["entry"][0]["changes"][0]["value"]
    value["contacts"][0] |= {"wa_id": "971500000001", "user_id": "AE.1"}
    value["messages"][0] |= {"from": "971500000001", "from_user_id": "AE.1", "id": "wamid.other"}
    await deliver(client, other)
    contact = await session.scalar(select(Contact.id).where(Contact.bsuid == "AE.77"))
    assert await delete_customer(UUID(a), contact, lambda _: "DELETE")
    assert await session.scalar(select(func.count()).select_from(WebhookEvent)) == 1
    assert (await only_chat(omar, a))["contact"]["phone"] == "+971500000001"
