"""Scenarios: inbox/ownership and inbox/quick-replies."""

import asyncio
from uuid import UUID

from tests.chats import chats, customer, only_chat
from tests.people import Person, add_member


async def call(who: Person, method: str, wid: str, chat: dict, path: str, body=None):
    return await who.call(method, f"/workspaces/{wid}/conversations/{chat['id']}{path}", json=body)


async def new_chat(who: Person, wid: str) -> dict:
    await (await customer(wid)).writes("Hi")
    return await only_chat(who, wid)


async def member_id(owner: Person, wid: str, name: str) -> str:
    items = (await owner.get(f"/workspaces/{wid}/members/names")).json()["items"]
    return next(item["id"] for item in items if item["name"] == name)


async def test_claim(sara: Person, omar: Person, a: str) -> None:
    chat = await new_chat(omar, a)
    claimed = await call(sara, "POST", a, chat, "/claim")
    assert claimed.json()["assigned_to"]["name"] == "Sara"
    assert (await only_chat(omar, a))["assigned_to"]["name"] == "Sara"
    assert (await call(sara, "POST", a, chat, "/claim")).status_code == 200, "already theirs"


async def test_two_at_once(sara: Person, omar: Person, a: str) -> None:
    chat = await new_chat(omar, a)
    answers = await asyncio.gather(*(call(who, "POST", a, chat, "/claim") for who in (sara, omar)))
    assert sorted(answer.status_code for answer in answers) == [200, 409]
    [won] = [answer.json() for answer in answers if answer.status_code == 200]
    [lost] = [answer.json() for answer in answers if answer.status_code == 409]
    assert lost["error"] == "already_assigned"
    assert lost["message"] == f"{won['assigned_to']['name']} just took this chat."


async def test_assign(sara: Person, omar: Person, a: str, people) -> None:
    chat = await new_chat(omar, a)
    body = {"member_id": await member_id(omar, a, "Sara")}
    assert (await call(omar, "PUT", a, chat, "/assignee", body)).json()["assigned_to"] == {
        "id": body["member_id"],
        "name": "Sara",
    }
    lina = people("Lina")
    await add_member(a, lina, ["chats.view_history", "chats.assign_others"])
    body = {"member_id": await member_id(omar, a, "Omar")}
    assert (await call(lina, "PUT", a, chat, "/assignee", body)).status_code == 200


async def test_not_allowed(sara: Person, omar: Person, a: str) -> None:
    chat = await new_chat(omar, a)
    body = {"member_id": await member_id(omar, a, "Omar")}
    answer = await call(sara, "PUT", a, chat, "/assignee", body)
    assert (answer.status_code, answer.json()["error"]) == (403, "forbidden")


async def test_release(sara: Person, omar: Person, a: str, people) -> None:
    chat = await new_chat(omar, a)
    lina = people("Lina")
    await add_member(a, lina)
    await call(sara, "POST", a, chat, "/claim")
    assert (await call(lina, "DELETE", a, chat, "/assignee")).status_code == 403
    assert (await call(sara, "DELETE", a, chat, "/assignee")).json()["assigned_to"] is None
    await call(sara, "POST", a, chat, "/claim")
    assert (await call(omar, "DELETE", a, chat, "/assignee")).json()["assigned_to"] is None


async def test_removed(sara: Person, omar: Person, a: str) -> None:
    for number in range(12):
        await (await customer(a, name=f"C{number}")).writes("Hi")
    for chat in await chats(omar, a):
        await call(sara, "POST", a, chat, "/claim")
    path = f"/workspaces/{a}/members"
    [member] = [m for m in (await omar.get(path)).json()["members"] if m["name"] == "Sara"]
    assert member["assigned_chats"] == 12
    await omar.delete(f"{path}/{member['id']}")
    assert [chat["assigned_to"] for chat in await chats(omar, a)] == [None] * 12
    [member] = [m for m in (await omar.get(path)).json()["members"] if m["name"] == "Sara"]
    assert member["assigned_chats"] == 0
    chat = (await chats(omar, a))[0]
    answer = await call(omar, "PUT", a, chat, "/assignee", {"member_id": member["id"]})
    assert answer.status_code == 422, "not to someone who was removed"


async def test_member_of_another_business(omar: Person, a: str, bilal: Person, b: str) -> None:
    chat = await new_chat(omar, a)
    body = {"member_id": await member_id(bilal, b, "Bilal")}
    answer = await call(omar, "PUT", a, chat, "/assignee", body)
    assert answer.status_code == 422
    assert (await only_chat(omar, a))["assigned_to"] is None


REPLY = {"title": "Delivery times", "body": "We deliver in 2 days."}


async def test_create(sara: Person, omar: Person, a: str) -> None:
    path = f"/workspaces/{a}/quick-replies"
    created = await omar.post(path, REPLY)
    assert created.status_code == 201, created.text
    assert (await sara.get(path)).json()["items"] == [created.json()]
    changed = await omar.patch(f"{path}/{created.json()['id']}", {"title": "Delivery"})
    assert changed.json() == {**created.json(), "title": "Delivery"}
    assert (await omar.delete(f"{path}/{created.json()['id']}")).status_code == 204
    assert (await sara.get(path)).json()["items"] == []


async def test_salesperson(sara: Person, omar: Person, a: str) -> None:
    path = f"/workspaces/{a}/quick-replies"
    created = (await omar.post(path, REPLY)).json()
    assert (await sara.post(path, REPLY)).status_code == 403
    assert (await sara.patch(f"{path}/{created['id']}", {"title": "B"})).status_code == 403
    assert (await sara.delete(f"{path}/{created['id']}")).status_code == 403


async def test_other_business(omar: Person, a: str, bilal: Person, b: str) -> None:
    theirs = (await bilal.post(f"/workspaces/{b}/quick-replies", REPLY)).json()
    path = f"/workspaces/{a}/quick-replies"
    assert (await omar.get(path)).json()["items"] == []
    assert (await omar.patch(f"{path}/{theirs['id']}", {"title": "B"})).status_code == 404
    assert (await omar.delete(f"{path}/{theirs['id']}")).status_code == 404
    assert UUID(theirs["id"])
