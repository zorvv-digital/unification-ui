"""Scenarios: contacts/custom-fields."""

from uuid import uuid4

from tests.helpers import eventually
from tests.modules.contacts.test_records import SARA
from tests.people import Person


async def add(who: Person, wid: str, label: str) -> dict:
    response = await who.post(f"/workspaces/{wid}/contact-fields", {"label": label})
    assert response.status_code == 201, response.text
    return response.json()


async def fields(who: Person, wid: str) -> dict:
    return (await who.get(f"/workspaces/{wid}/contact-fields")).json()


async def contact_with(who: Person, wid: str, values: dict) -> str:
    """Adds Sara with these values and returns the path of the contact."""
    contact = (await who.post(f"/workspaces/{wid}/contacts", SARA)).json()
    path = f"/workspaces/{wid}/contacts/{contact['id']}"
    response = await who.patch(path, {"fields": values})
    assert response.status_code == 200, response.text
    return path


async def test_created(sara: Person, omar: Person, a: str) -> None:
    city = await add(omar, a, "City")
    assert city["contacts_with_value"] == 0
    path = await contact_with(sara, a, {city["id"]: "Dubai"})
    assert (await sara.get(path)).json()["fields"] == {city["id"]: "Dubai"}
    assert await fields(sara, a) == {
        "items": [{**city, "contacts_with_value": 1}],
        "used": 1,
        "limit": 10,
    }


async def test_eleventh_field(omar: Person, a: str) -> None:
    for number in range(10):
        await add(omar, a, f"Field {number}")
    response = await omar.post(f"/workspaces/{a}/contact-fields", {"label": "Eleven"})
    assert (response.status_code, response.json()["error"]) == (403, "limit_reached")
    message = "You've reached 10 fields. Delete one to add another."
    assert response.json()["message"] == message


async def test_salesperson(sara: Person, omar: Person, a: str) -> None:
    city = await add(omar, a, "City")
    path = f"/workspaces/{a}/contact-fields"
    assert (await sara.post(path, {"label": "Car"})).status_code == 403
    assert (await sara.patch(f"{path}/{city['id']}", {"label": "Car"})).status_code == 403
    assert (await sara.delete(f"{path}/{city['id']}")).status_code == 403


async def test_rename(omar: Person, a: str) -> None:
    city = await add(omar, a, "City")
    path = await contact_with(omar, a, {city["id"]: "Dubai"})
    renamed = await omar.patch(f"/workspaces/{a}/contact-fields/{city['id']}", {"label": "Emirate"})
    assert (renamed.json()["label"], renamed.json()["contacts_with_value"]) == ("Emirate", 1)
    assert (await omar.get(path)).json()["fields"] == {city["id"]: "Dubai"}


async def test_same_label_twice(omar: Person, a: str) -> None:
    await add(omar, a, "City")
    car = await add(omar, a, "Car")
    path = f"/workspaces/{a}/contact-fields"
    for response in (
        await omar.post(path, {"label": "city"}),
        await omar.patch(f"{path}/{car['id']}", {"label": "CITY"}),
    ):
        assert response.status_code == 422
        assert "label" in response.json()["fields"]


async def test_order(omar: Person, a: str) -> None:
    for label in ("One", "Two", "Three"):
        await add(omar, a, label)
    three = (await fields(omar, a))["items"][2]
    await omar.patch(f"/workspaces/{a}/contact-fields/{three['id']}", {"position": 1})
    items = (await fields(omar, a))["items"]
    assert [(item["position"], item["label"]) for item in items] == [
        (1, "Three"),
        (2, "One"),
        (3, "Two"),
    ]


async def test_delete_removes_the_values(omar: Person, a: str, workers: None) -> None:
    city, car = await add(omar, a, "City"), await add(omar, a, "Car")
    path = await contact_with(omar, a, {city["id"]: "Dubai", car["id"]: "Patrol"})
    deleted = await omar.delete(f"/workspaces/{a}/contact-fields/{city['id']}")
    assert deleted.status_code == 204

    async def gone() -> bool:
        return (await omar.get(path)).json()["fields"] == {car["id"]: "Patrol"}

    await eventually(gone)


async def test_only_the_changed_values(omar: Person, a: str) -> None:
    city, car = await add(omar, a, "City"), await add(omar, a, "Car")
    path = await contact_with(omar, a, {city["id"]: "Dubai", car["id"]: "Patrol"})
    changed = await omar.patch(path, {"fields": {city["id"]: None}})
    assert changed.json()["fields"] == {car["id"]: "Patrol"}


async def test_unknown_field(omar: Person, a: str) -> None:
    contact = (await omar.post(f"/workspaces/{a}/contacts", SARA)).json()
    path = f"/workspaces/{a}/contacts/{contact['id']}"
    assert (await omar.patch(path, {"fields": {str(uuid4()): "x"}})).status_code == 422


async def test_other_business(omar: Person, a: str, bilal: Person, b: str) -> None:
    theirs = await add(bilal, b, "City")
    path = f"/workspaces/{a}/contact-fields/{theirs['id']}"
    assert (await omar.patch(path, {"label": "Mine"})).status_code == 404
    assert (await omar.delete(path)).status_code == 404
    assert (await fields(omar, a))["items"] == []
    contact = (await omar.post(f"/workspaces/{a}/contacts", SARA)).json()
    response = await omar.patch(
        f"/workspaces/{a}/contacts/{contact['id']}", {"fields": {theirs["id"]: "x"}}
    )
    assert response.status_code == 422
