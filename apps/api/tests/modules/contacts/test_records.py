"""Scenarios: contacts/records."""

import asyncio
import csv
from datetime import UTC, datetime, timedelta
from io import StringIO
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_sessionmaker
from app.modules.channels.models import ChannelAccount
from app.modules.channels.service import add_test_channels
from app.modules.contacts.models import Contact
from app.modules.contacts.service import count_new_leads, resolve_contact
from app.ports.channel import Recipient
from tests.people import Person, add_member

NOW = datetime.now(UTC)
SARA = {"name": "Sara", "phone": "050 987 6543"}


async def channel(wid: str, type: str) -> ChannelAccount:
    async with get_sessionmaker()() as session:
        await add_test_channels(session, UUID(wid))
        return await session.scalar(
            select(ChannelAccount).where(
                ChannelAccount.workspace_id == UUID(wid), ChannelAccount.type == type
            )
        )


async def wrote(account: ChannelAccount, at: datetime = NOW, **who: str) -> Contact:
    """A customer writes: what the inbox does with each message."""
    async with get_sessionmaker()() as session:
        contact = await resolve_contact(session, account, Recipient(**who), at)
        await session.commit()
        return contact


async def contacts(who: Person, wid: str, **query) -> list[dict]:
    return (await who.get(f"/workspaces/{wid}/contacts", **query)).json()["items"]


async def test_new_customer(omar: Person, a: str) -> None:
    await wrote(await channel(a, "instagram"), external_id="17", username="sara.styles")
    [contact] = await contacts(omar, a)
    assert (contact["channel"], contact["name"]) == ("instagram", "sara.styles")
    assert contact["phone"] is None


async def test_known_customer(omar: Person, a: str) -> None:
    account = await channel(a, "messenger")
    await wrote(account, NOW - timedelta(days=1), external_id="17", name="Khalid")
    await wrote(account, NOW, external_id="17", name="Khalid Ali")
    await wrote(account, NOW - timedelta(days=9), external_id="17", name="Khalid Ali")
    [contact] = await contacts(omar, a)
    assert contact["name"] == "Khalid Ali"
    assert datetime.fromisoformat(contact["last_message_at"]) == NOW, "never goes back"


async def test_same_person_on_two_channels(omar: Person, a: str) -> None:
    await wrote(await channel(a, "instagram"), external_id="17", name="Sara")
    await wrote(await channel(a, "messenger"), external_id="17", name="Sara")
    assert len(await contacts(omar, a)) == 2


async def test_parallel_first_messages(omar: Person, a: str) -> None:
    account = await channel(a, "whatsapp")
    found = await asyncio.gather(
        *(wrote(account, bsuid="AE.1", wa_id="971509876543") for _ in range(5))
    )
    assert len({contact.id for contact in found}) == 1
    assert len(await contacts(omar, a)) == 1


async def test_whatsapp_without_a_phone(omar: Person, a: str) -> None:
    account = await channel(a, "whatsapp")
    first = await wrote(account, bsuid="AE.1", name="Sara")
    assert (await contacts(omar, a))[0]["phone"] is None
    # The phone may come later: still the same person.
    assert (await wrote(account, bsuid="AE.1", wa_id="971509876543")).id == first.id
    assert (await contacts(omar, a))[0]["phone"] == "+971509876543"


async def test_without_any_name_the_phone_is_the_name(omar: Person, a: str) -> None:
    await wrote(await channel(a, "whatsapp"), wa_id="971509876543")
    assert (await contacts(omar, a))[0]["name"] == "+971509876543"


async def test_search(omar: Person, a: str) -> None:
    await omar.post(f"/workspaces/{a}/contacts", SARA)
    await omar.post(f"/workspaces/{a}/contacts", {"name": "Lina", "phone": "0501112222"})
    for q in ("Sar", "sara", "0509876", "+971 50 987", "509876543"):
        assert [c["name"] for c in await contacts(omar, a, q=q)] == ["Sara"], q
    assert await contacts(omar, a, q="%") == []


async def test_filter(omar: Person, a: str) -> None:
    await omar.post(f"/workspaces/{a}/contacts", SARA)
    await wrote(await channel(a, "instagram"), external_id="17", name="Khalid")
    assert [c["name"] for c in await contacts(omar, a, channel="instagram")] == ["Khalid"]


async def test_newest_message_first_in_pages(omar: Person, a: str) -> None:
    account = await channel(a, "instagram")
    for number in range(52):
        at = NOW - timedelta(minutes=number)
        await wrote(account, at, external_id=str(number), name=f"{number}")
    path = f"/workspaces/{a}/contacts"
    first = (await omar.get(path)).json()
    second = (await omar.get(path, cursor=first["next_cursor"])).json()
    listed = [contact["name"] for contact in first["items"] + second["items"]]
    assert listed == [str(number) for number in range(52)]
    assert second["next_cursor"] is None


async def test_phone_hidden(omar: Person, a: str, people) -> None:
    lina = people("Lina")
    await add_member(a, lina, ["contacts.export"])
    sara = (await omar.post(f"/workspaces/{a}/contacts", SARA)).json()
    await wrote(await channel(a, "whatsapp"), wa_id="971501112222")

    listed = await contacts(lina, a)
    details = (await lina.get(f"/workspaces/{a}/contacts/{sara['id']}")).text
    export = (await lina.get(f"/workspaces/{a}/contacts/export.csv")).text
    for text in (str(listed), details, export):
        assert "987654" not in text
        assert "111222" not in text, "not in the name either"
    assert {contact["phone"][:4] for contact in listed} == {"+971"}
    assert await contacts(lina, a, q="0509876543") == [], "searching would give it away"


async def test_added(omar: Person, a: str) -> None:
    response = await omar.post(f"/workspaces/{a}/contacts", SARA)
    assert response.status_code == 201, response.text
    contact = response.json()
    assert (contact["channel"], contact["phone"]) == ("whatsapp", "+971509876543")
    assert contact["last_message_at"] is None
    assert contact["conversation_id"] is None, "nothing to open: only a template can start it"


async def test_already_saved(omar: Person, a: str) -> None:
    sara = (await omar.post(f"/workspaces/{a}/contacts", SARA)).json()
    again = await omar.post(f"/workspaces/{a}/contacts", {"name": "S.", "phone": "+971509876543"})
    assert (again.status_code, again.json()["error"]) == (409, "contact_exists")
    assert again.json()["message"] == "This number is already saved as Sara."
    assert again.json()["contact_id"] == sara["id"]


@pytest.mark.parametrize("phone", ["12", "hello", "050 98", ""])
async def test_bad_phone(omar: Person, a: str, phone: str) -> None:
    response = await omar.post(f"/workspaces/{a}/contacts", {"name": "Sara", "phone": phone})
    assert response.status_code == 422
    assert response.json()["fields"] == {"phone": "Enter a valid number, for example 050 123 4567."}


async def test_hand_made_contact_is_found_by_the_first_message(omar: Person, a: str) -> None:
    sara = (await omar.post(f"/workspaces/{a}/contacts", SARA)).json()
    account = await channel(a, "whatsapp")
    found = await wrote(account, bsuid="AE.1", wa_id="971509876543", name="S")
    assert str(found.id) == sara["id"]
    assert [contact["name"] for contact in await contacts(omar, a)] == ["Sara"], "our name stays"


async def test_new_needs_the_permission_to_reply(omar: Person, a: str, people) -> None:
    lina = people("Lina")
    await add_member(a, lina, [])
    assert (await lina.post(f"/workspaces/{a}/contacts", SARA)).status_code == 403


async def test_edit(sara: Person, omar: Person, a: str) -> None:
    contact = (await omar.post(f"/workspaces/{a}/contacts", SARA)).json()
    path = f"/workspaces/{a}/contacts/{contact['id']}"
    changed = (await sara.patch(path, {"name": "Sara Ali", "birthday": "1995-08-01"})).json()
    assert (changed["name"], changed["birthday"]) == ("Sara Ali", "1995-08-01")
    assert (await sara.patch(path, {"birthday": None})).json()["birthday"] is None
    assert (await sara.patch(path, {"name": None})).status_code == 422


async def test_returns(omar: Person, a: str) -> None:
    account = await channel(a, "whatsapp")
    before = await wrote(account, wa_id="971509876543", name="Sara")
    path = f"/workspaces/{a}/contacts/{before.id}"
    assert (await omar.delete(path)).status_code == 204
    assert await contacts(omar, a) == []
    assert (await omar.get(path)).status_code == 404

    after = await wrote(account, wa_id="971509876543", name="Sara")
    assert after.id == before.id
    assert len(await contacts(omar, a)) == 1


async def test_a_deleted_contact_can_be_added_again(omar: Person, a: str) -> None:
    contact = (await omar.post(f"/workspaces/{a}/contacts", SARA)).json()
    await omar.delete(f"/workspaces/{a}/contacts/{contact['id']}")
    again = await omar.post(f"/workspaces/{a}/contacts", SARA | {"name": "Sara Ali"})
    assert again.status_code == 201
    assert (again.json()["id"], again.json()["name"]) == (contact["id"], "Sara Ali")


async def test_not_allowed(sara: Person, omar: Person, a: str) -> None:
    contact = (await omar.post(f"/workspaces/{a}/contacts", SARA)).json()
    response = await sara.delete(f"/workspaces/{a}/contacts/{contact['id']}")
    assert (response.status_code, response.json()["error"]) == (403, "forbidden")
    assert len(await contacts(omar, a)) == 1


async def test_delete_with_the_permission(omar: Person, a: str, people) -> None:
    lina = people("Lina")
    await add_member(a, lina, ["contacts.delete"])
    contact = (await omar.post(f"/workspaces/{a}/contacts", SARA)).json()
    path = f"/workspaces/{a}/contacts/{contact['id']}"
    assert (await lina.delete(path)).status_code == 204


async def test_export(omar: Person, a: str) -> None:
    field = (await omar.post(f"/workspaces/{a}/contact-fields", {"label": "City"})).json()
    contact = (await omar.post(f"/workspaces/{a}/contacts", SARA)).json()
    path = f"/workspaces/{a}/contacts"
    await omar.patch(f"{path}/{contact['id']}", {"fields": {field["id"]: "دبي"}})
    await wrote(await channel(a, "instagram"), external_id="17", name="=1+1")

    response = await omar.get(f"{path}/export.csv")
    assert response.headers["content-type"].startswith("text/csv")
    rows = list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
    assert list(rows[0]) == ["name", "channel", "phone", "tags", "last_message", "City"]
    assert {row["name"]: row["City"] for row in rows} == {"Sara": "دبي", "'=1+1": ""}
    assert rows[1]["name"] == "Sara" or rows[0]["name"] == "Sara"

    only = (await omar.get(f"{path}/export.csv", channel="whatsapp")).content.decode("utf-8-sig")
    assert "Sara" in only
    assert "1+1" not in only


async def test_export_denied(sara: Person, a: str) -> None:
    assert (await sara.get(f"/workspaces/{a}/contacts/export.csv")).status_code == 403


async def test_count_new_leads(session: AsyncSession, omar: Person, a: str, b: str) -> None:
    account = await channel(a, "instagram")
    await wrote(account, NOW - timedelta(days=2), external_id="1")
    await wrote(account, NOW, external_id="1")
    await wrote(account, NOW, external_id="2")
    await omar.post(f"/workspaces/{a}/contacts", SARA)  # never wrote
    day = (NOW - timedelta(days=1), NOW + timedelta(seconds=1))
    assert await count_new_leads(session, UUID(a), *day) == 1
    assert await count_new_leads(session, UUID(b), *day) == 0


async def test_other_business(omar: Person, a: str, bilal: Person, b: str) -> None:
    theirs = (await bilal.post(f"/workspaces/{b}/contacts", SARA)).json()
    path = f"/workspaces/{a}/contacts/{theirs['id']}"
    assert (await omar.get(path)).status_code == 404
    assert (await omar.patch(path, {"name": "Mine"})).status_code == 404
    assert (await omar.delete(path)).status_code == 404
    assert await contacts(omar, a) == []
    assert "Sara" not in (await omar.get(f"/workspaces/{a}/contacts/export.csv")).text
    assert (await omar.post(f"/workspaces/{a}/contacts", SARA)).status_code == 201


async def test_unknown_contact(omar: Person, a: str) -> None:
    assert (await omar.get(f"/workspaces/{a}/contacts/{uuid4()}")).status_code == 404


async def test_one_row_per_number(session: AsyncSession, omar: Person, a: str) -> None:
    """Two people add the same number at the same moment."""
    path = f"/workspaces/{a}/contacts"
    answers = await asyncio.gather(*(omar.post(path, SARA) for _ in range(4)))
    assert sorted(answer.status_code for answer in answers) == [201, 409, 409, 409]
    assert await session.scalar(select(func.count()).select_from(Contact)) == 1
