"""Scenarios: tagging/tags."""

import asyncio
import csv
from io import StringIO
from uuid import UUID

import pytest

from tests.ai import PlannedAi, think, turn_on
from tests.chats import chats, customer, only_chat
from tests.modules.contacts.test_records import SARA, contacts
from tests.people import Person
from tests.realtime.test_events import next_event, open_stream

PHONES = {"name": "Phones", "description": "Smartphones and their covers", "color": "teal"}


async def tags(who: Person, wid: str) -> dict:
    answer = await who.get(f"/workspaces/{wid}/tags")
    assert answer.status_code == 200, answer.text
    return answer.json()


async def new_tag(who: Person, wid: str, **more: str) -> dict:
    answer = await who.post(f"/workspaces/{wid}/tags", PHONES | more)
    assert answer.status_code == 201, answer.text
    return answer.json()


async def new_contact(who: Person, wid: str, **more: str) -> str:
    """The path of the contact."""
    contact = (await who.post(f"/workspaces/{wid}/contacts", SARA | more)).json()
    return f"/workspaces/{wid}/contacts/{contact['id']}"


async def put_on(who: Person, contact: str, tag: dict) -> dict:
    answer = await who.post(f"{contact}/tags", {"tag_id": tag["id"]})
    assert answer.status_code == 200, answer.text
    return answer.json()


def names(shown: dict) -> list[str]:
    return [tag["name"] for tag in shown["tags"]]


async def test_defaults(omar: Person, a: str) -> None:
    """They can be removed."""
    found = await tags(omar, a)
    assert [tag["name"] for tag in found["items"]] == ["Electronics", "Fashion", "Home"]
    assert all(tag["description"] and tag["contact_count"] == 0 for tag in found["items"])
    assert (found["used"], found["limit"], found["auto_tagging"]) == (3, 50, True)
    for tag in found["items"]:
        assert (await omar.delete(f"/workspaces/{a}/tags/{tag['id']}")).status_code == 204
    assert (await tags(omar, a))["items"] == []


async def test_create_and_change(omar: Person, sara: Person, a: str) -> None:
    tag = await new_tag(omar, a, name=" Phones ")
    assert tag.pop("id")
    assert tag == PHONES | {"contact_count": 0}
    path = f"/workspaces/{a}/tags"
    tag = (await tags(sara, a))["items"][-1]  # everyone sees them, by name
    assert tag["name"] == "Phones"
    answer = await omar.patch(f"{path}/{tag['id']}", {"color": "red", "description": ""})
    assert answer.json() == tag | {"color": "red", "description": ""}


async def test_duplicate(omar: Person, a: str) -> None:
    tag = await new_tag(omar, a)
    path = f"/workspaces/{a}/tags"
    for answer in (
        await omar.post(path, PHONES | {"name": "phones"}),
        await omar.patch(f"{path}/{(await tags(omar, a))['items'][0]['id']}", {"name": "phones"}),
    ):
        assert answer.status_code == 422
        assert answer.json()["fields"] == {"name": "You already have a tag named 'phones'."}
    assert (await omar.patch(f"{path}/{tag['id']}", {"name": "PHONES"})).status_code == 200


@pytest.mark.parametrize(
    "wrong",
    [{"name": " "}, {"name": "x" * 41}, {"description": "x" * 501}, {"color": "#ff0000"}],
    ids=str,
)
async def test_wrong_tag(omar: Person, a: str, wrong: dict) -> None:
    [first, *_] = (await tags(omar, a))["items"]
    path = f"/workspaces/{a}/tags"
    assert (await omar.post(path, PHONES | wrong)).status_code == 422
    assert (await omar.patch(f"{path}/{first['id']}", wrong)).status_code == 422
    assert (await omar.patch(f"{path}/{first['id']}", {"name": None})).status_code == 422


async def test_limit(omar: Person, a: str) -> None:
    for number in range(46):
        await new_tag(omar, a, name=f"Tag {number}")
    # Two at once: only one still fits.
    answers = await asyncio.gather(
        *(omar.post(f"/workspaces/{a}/tags", PHONES | {"name": name}) for name in ("X", "Y"))
    )
    assert sorted(answer.status_code for answer in answers) == [201, 403]
    [refused] = [answer.json() for answer in answers if answer.status_code == 403]
    assert refused["error"] == "limit_reached"
    assert refused["message"] == "You've reached 50 tags. Delete one to add another."
    assert (await tags(omar, a))["used"] == 50


async def test_salesperson(omar: Person, sara: Person, a: str) -> None:
    tag = await new_tag(omar, a)
    path = f"/workspaces/{a}/tags"
    for answer in (
        await sara.post(path, PHONES | {"name": "Mine"}),
        await sara.patch(f"{path}/{tag['id']}", {"name": "Mine"}),
        await sara.delete(f"{path}/{tag['id']}"),
        await sara.patch(f"/workspaces/{a}/settings/tagging", {"auto_tagging": False}),
    ):
        assert answer.status_code == 403
    found = await tags(omar, a)
    assert (found["used"], found["auto_tagging"]) == (4, True)


async def test_delete(omar: Person, a: str) -> None:
    """The confirm shows how many contacts have it: the ones that the team can see."""
    phones = await new_tag(omar, a)
    paths = [await new_contact(omar, a, phone=f"050 000 000{n}") for n in range(3)]
    for path in paths:
        await put_on(omar, path, phones)
    await omar.delete(paths[2])
    [count] = [t["contact_count"] for t in (await tags(omar, a))["items"] if t["name"] == "Phones"]
    assert count == 2
    assert (await omar.delete(f"/workspaces/{a}/tags/{phones['id']}")).status_code == 204
    assert [contact["tags"] for contact in await contacts(omar, a)] == [[], []]


async def test_several(omar: Person, sara: Person, a: str, ai: PlannedAi) -> None:
    """Anyone in the team. Contact, chat and the AI see them."""
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    assert chat["tags"] == []
    contact = f"/workspaces/{a}/contacts/{chat['contact']['id']}"
    phones, fashion = await new_tag(omar, a), (await tags(omar, a))["items"][1]
    await put_on(sara, contact, phones)
    for _ in range(2):  # a double click
        shown = await put_on(sara, contact, fashion)
    expected = [
        {"id": fashion["id"], "name": "Fashion", "color": "pink", "ai": False},
        {"id": phones["id"], "name": "Phones", "color": "teal", "ai": False},
    ]
    assert shown["tags"] == expected
    assert (await omar.get(contact)).json()["tags"] == expected
    assert (await contacts(omar, a))[0]["tags"] == expected
    assert (await only_chat(omar, a))["tags"] == expected
    one = await omar.get(f"/workspaces/{a}/conversations/{chat['id']}")
    assert one.json()["tags"] == expected
    ai.will("Hello")
    await think()
    assert "Interested in: Fashion, Phones" in ai.inputs[0].prompt

    left = await sara.delete(f"{contact}/tags/{fashion['id']}")
    assert names(left.json()) == ["Phones"]


async def test_filters_and_export(omar: Person, a: str) -> None:
    for name in ("Khalid", "Lina"):
        await (await customer(a, name=name)).writes("Hi")
    phones, cases = await new_tag(omar, a), await new_tag(omar, a, name="=Cases")
    path = f"/workspaces/{a}/contacts"
    [khalid] = await contacts(omar, a, q="Khalid")
    for tag in (phones, cases):
        await put_on(omar, f"{path}/{khalid['id']}", tag)
    assert [c["name"] for c in await contacts(omar, a, tag_id=phones["id"])] == ["Khalid"]
    found = await chats(omar, a, tag_id=phones["id"])
    assert [chat["contact"]["name"] for chat in found] == ["Khalid"]

    async def export(**query: str) -> dict[str, str]:
        file = (await omar.get(f"{path}/export.csv", **query)).content.decode("utf-8-sig")
        return {row["name"]: row["tags"] for row in csv.DictReader(StringIO(file))}

    assert await export() == {"Khalid": "'=Cases, Phones", "Lina": ""}
    assert await export(tag_id=phones["id"]) == {"Khalid": "'=Cases, Phones"}


async def test_open_screens_see_a_change(server: str, omar: Person, a: str) -> None:
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    contact = f"/workspaces/{a}/contacts/{chat['contact']['id']}"
    async with open_stream(server, omar, UUID(a)) as lines:
        phones = await new_tag(omar, a)
        assert await next_event(lines) == ("event: tags.updated", "data: {}")
        await put_on(omar, contact, phones)
        assert await next_event(lines) == (
            "event: conversation.updated",
            f'data: {{"conversation_id": "{chat["id"]}"}}',
        )


async def test_foreign_tag(omar: Person, a: str, bilal: Person, b: str) -> None:
    theirs = await new_tag(bilal, b)
    contact = await new_contact(omar, a)
    assert (await omar.post(f"{contact}/tags", {"tag_id": theirs["id"]})).status_code == 404
    assert (await omar.delete(f"{contact}/tags/{theirs['id']}")).status_code == 404
    await put_on(bilal, await new_contact(bilal, b), theirs)
    assert await contacts(omar, a, tag_id=theirs["id"]) == []
    assert await chats(omar, a, tag_id=theirs["id"]) == []
    assert theirs["id"] not in str(await tags(omar, a))
    # The other way round: their contact, my tag.
    [their_contact] = await contacts(bilal, b)
    mine = (await tags(omar, a))["items"][0]
    path = f"/workspaces/{a}/contacts/{their_contact['id']}/tags"
    assert (await omar.post(path, {"tag_id": mine["id"]})).status_code == 404
