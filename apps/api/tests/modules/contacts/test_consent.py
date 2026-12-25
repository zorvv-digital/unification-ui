"""Scenarios: contacts/consent."""

from uuid import UUID

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_sessionmaker
from app.modules.contacts.models import Contact, ContactConsentEvent
from app.modules.contacts.service import on_customer_text
from tests.modules.contacts.test_records import SARA, channel, contacts, wrote
from tests.people import Person


async def add(who: Person, wid: str, **more) -> dict:
    return (await who.post(f"/workspaces/{wid}/contacts", {**SARA, **more})).json()


async def writes(contact_id: str, text: str) -> None:
    async with get_sessionmaker()() as session:
        contact = await session.get_one(Contact, UUID(contact_id))
        await on_customer_text(session, contact, text)
        await session.commit()


async def events(session: AsyncSession) -> list[tuple]:
    rows = await session.execute(
        select(
            ContactConsentEvent.agreed, ContactConsentEvent.source, ContactConsentEvent.user_id
        ).order_by(ContactConsentEvent.created_at)
    )
    return [tuple(row) for row in rows]


async def test_first_message(omar: Person, a: str) -> None:
    await wrote(await channel(a, "whatsapp"), wa_id="971509876543")
    assert (await contacts(omar, a))[0]["agreed_to_offers"] is False


async def test_salesperson_switches_on(
    sara: Person, omar: Person, a: str, session: AsyncSession
) -> None:
    contact = await add(omar, a)
    path = f"/workspaces/{a}/contacts/{contact['id']}"
    changed = (await sara.patch(path, {"agreed_to_offers": True})).json()
    assert changed["agreed_to_offers"] is True
    await sara.patch(path, {"agreed_to_offers": True})  # no change, no event
    assert await events(session) == [(True, "person", sara.id)]


async def test_new_contact_ticked(omar: Person, a: str, session: AsyncSession) -> None:
    contact = await add(omar, a, agreed_to_offers=True)
    assert contact["agreed_to_offers"] is True
    assert await events(session) == [(True, "new_contact", omar.id)]


@pytest.mark.parametrize("text", ["stop", "STOP", " Stop\n", "إيقاف"])
async def test_stop(omar: Person, a: str, session: AsyncSession, text: str) -> None:
    contact = await add(omar, a, agreed_to_offers=True)
    await writes(contact["id"], text)
    assert (await contacts(omar, a))[0]["agreed_to_offers"] is False
    assert (await events(session))[-1] == (False, "stop", None)


@pytest.mark.parametrize("text", ["I'll stop by the shop", "stop!", "don't stop"])
async def test_stop_inside_a_sentence(omar: Person, a: str, text: str) -> None:
    contact = await add(omar, a, agreed_to_offers=True)
    await writes(contact["id"], text)
    assert (await contacts(omar, a))[0]["agreed_to_offers"] is True


async def test_only_on_whatsapp(omar: Person, a: str) -> None:
    contact = await wrote(await channel(a, "instagram"), external_id="17")
    response = await omar.patch(
        f"/workspaces/{a}/contacts/{contact.id}", {"agreed_to_offers": True}
    )
    assert response.status_code == 422


async def test_other_business(omar: Person, a: str, bilal: Person, b: str) -> None:
    mine = await add(omar, a, agreed_to_offers=True)
    await add(bilal, b, agreed_to_offers=True)
    await writes(mine["id"], "STOP")
    assert (await contacts(omar, a))[0]["agreed_to_offers"] is False
    assert (await contacts(bilal, b))[0]["agreed_to_offers"] is True
