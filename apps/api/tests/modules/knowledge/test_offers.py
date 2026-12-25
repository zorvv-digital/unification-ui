"""Scenarios: ai/offers."""

from datetime import UTC, date, datetime, timedelta

import pytest

from app.modules.knowledge.offers import offer_status, today_in
from tests.people import Person, add_member

TODAY = today_in("Asia/Dubai")
DAY = timedelta(days=1)


def offer(**more) -> dict:
    return {
        "title": "Weekend offer",
        "discount_type": "percent",
        "discount_value": "10",
        "valid_to": str(TODAY + 2 * DAY),
        **more,
    }


async def add(who: Person, wid: str, **more) -> dict:
    response = await who.post(f"/workspaces/{wid}/offers", offer(**more))
    assert response.status_code == 201, response.text
    return response.json()


async def product(who: Person, wid: str, name: str = "iPhone 16") -> str:
    return (await who.post(f"/workspaces/{wid}/products", {"name": name})).json()["id"]


async def test_percent(omar: Person, a: str) -> None:
    created = await add(omar, a)
    assert (created["discount_value"], created["status"]) == ("10.00", "active")
    assert created["valid_from"] == str(TODAY)
    assert (await omar.get(f"/workspaces/{a}/offers")).json()["items"] == [created]


async def test_aed(omar: Person, a: str) -> None:
    created = await add(omar, a, discount_type="aed", discount_value="150.50")
    assert (created["discount_type"], created["discount_value"]) == ("aed", "150.50")


@pytest.mark.parametrize("value", [("percent", "101"), ("percent", "0"), ("aed", "0")])
async def test_impossible_discount(omar: Person, a: str, value: tuple[str, str]) -> None:
    body = offer(discount_type=value[0], discount_value=value[1])
    response = await omar.post(f"/workspaces/{a}/offers", body)
    assert response.status_code == 422
    assert "discount_value" in response.json()["fields"]


async def test_for_some_products(omar: Person, a: str) -> None:
    ids = sorted([await product(omar, a, "iPhone 16"), await product(omar, a, "Pixel 10")])
    created = await add(omar, a, all_products=False, product_ids=ids)
    assert (created["all_products"], sorted(created["product_ids"])) == (False, ids)

    path = f"/workspaces/{a}/offers/{created['id']}"
    changed = (await omar.patch(path, {"product_ids": ids[:1]})).json()
    assert changed["product_ids"] == ids[:1]

    await omar.delete(f"/workspaces/{a}/products/{ids[0]}")
    listed = (await omar.get(f"/workspaces/{a}/offers")).json()["items"][0]
    assert (listed["all_products"], listed["product_ids"]) == (False, [])


async def test_all_products_forgets_the_chosen_ones(omar: Person, a: str) -> None:
    created = await add(omar, a, all_products=False, product_ids=[await product(omar, a)])
    path = f"/workspaces/{a}/offers/{created['id']}"
    changed = (await omar.patch(path, {"all_products": True})).json()
    assert (changed["all_products"], changed["product_ids"]) == (True, [])


async def test_some_products_needs_a_product(omar: Person, a: str) -> None:
    response = await omar.post(f"/workspaces/{a}/offers", offer(all_products=False))
    assert "product_ids" in response.json()["fields"]


async def test_expired(omar: Person, a: str) -> None:
    created = await add(omar, a, valid_from=str(TODAY - 9 * DAY), valid_to=str(TODAY - DAY))
    assert created["status"] == "expired"


async def test_off(omar: Person, a: str) -> None:
    created = await add(omar, a)
    path = f"/workspaces/{a}/offers/{created['id']}"
    assert (await omar.patch(path, {"enabled": False})).json()["status"] == "off"


def test_status_on_each_day() -> None:
    start, end = date(2027, 3, 1), date(2027, 3, 15)
    days = {
        date(2027, 2, 28): "scheduled",
        start: "active",
        end: "active",
        date(2027, 3, 16): "expired",
    }
    assert {day: offer_status(True, start, end, day) for day in days} == days
    assert offer_status(False, start, end, start) == "off"


def test_today_is_the_day_of_the_business() -> None:
    evening = datetime(2027, 3, 1, 21, tzinfo=UTC)
    assert today_in("Asia/Dubai", evening) == date(2027, 3, 2)
    assert today_in("Europe/London", evening) == date(2027, 3, 1)


async def test_wrong_dates(omar: Person, a: str) -> None:
    path = f"/workspaces/{a}/offers"
    dates = {"valid_from": str(TODAY), "valid_to": str(TODAY - DAY)}
    response = await omar.post(path, offer(**dates))
    assert response.status_code == 422
    assert response.json()["fields"] == {"valid_to": "The end date must be after the start date."}
    assert (await omar.get(path)).json()["items"] == []

    created = await add(omar, a)
    later = {"valid_from": str(TODAY + 9 * DAY)}
    assert (await omar.patch(f"{path}/{created['id']}", later)).status_code == 422


async def test_no_permission(people, a: str, omar: Person) -> None:
    created = await add(omar, a)
    lina, nora = people("Lina"), people("Nora")
    await add_member(a, lina, ["knowledge.edit"])
    await add_member(a, nora, ["offers.edit"])
    path = f"/workspaces/{a}/offers"
    assert (await lina.patch(f"{path}/{created['id']}", {"title": "B"})).status_code == 403
    assert (await lina.post(path, offer())).status_code == 403
    assert (await lina.delete(f"{path}/{created['id']}")).status_code == 403
    assert (await lina.get(path)).status_code == 200
    assert (await nora.patch(f"{path}/{created['id']}", {"title": "B"})).status_code == 200


async def test_other_business(omar: Person, a: str, bilal: Person, b: str) -> None:
    theirs = await add(bilal, b)
    path = f"/workspaces/{a}/offers"
    assert (await omar.get(path)).json()["items"] == []
    assert (await omar.patch(f"{path}/{theirs['id']}", {"title": "Mine"})).status_code == 404
    assert (await omar.delete(f"{path}/{theirs['id']}")).status_code == 404
    their_product = await product(bilal, b)
    response = await omar.post(path, offer(all_products=False, product_ids=[their_product]))
    assert response.status_code == 422, "a product of B can't be in an offer of A"
