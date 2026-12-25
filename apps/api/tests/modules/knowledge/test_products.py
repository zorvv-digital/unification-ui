"""Scenarios: ai/products."""

from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.modules.plans.service import set_limits
from tests.people import Person, add_member

PNG = b"\x89PNG\r\n\x1a\n picture"


async def add(who: Person, wid: str, name: str, **more) -> dict:
    response = await who.post(f"/workspaces/{wid}/products", {"name": name, **more})
    assert response.status_code == 201, response.text
    return response.json()


async def names(who: Person, wid: str, **query) -> list[str]:
    response = await who.get(f"/workspaces/{wid}/products", **query)
    return [item["name"] for item in response.json()["items"]]


async def test_added(omar: Person, a: str) -> None:
    product = await add(omar, a, "iPhone 16", price_aed="3199.00", category="Phones")
    assert product["price_aed"] == "3199.00"
    assert product["enabled"] is True
    listed = (await omar.get(f"/workspaces/{a}/products")).json()["items"]
    assert listed == [product]


async def test_switched_off(omar: Person, a: str) -> None:
    """The team still sees it. That the AI doesn't is tested with the AI."""
    product = await add(omar, a, "iPhone 16")
    path = f"/workspaces/{a}/products/{product['id']}"
    assert (await omar.patch(path, {"enabled": False})).json()["enabled"] is False
    assert await names(omar, a) == ["iPhone 16"]


async def test_no_permission(sara: Person, omar: Person, a: str) -> None:
    product = await add(omar, a, "iPhone 16")
    path = f"/workspaces/{a}/products"
    assert await names(sara, a) == ["iPhone 16"]
    for response in (
        await sara.post(path, {"name": "Pixel"}),
        await sara.patch(f"{path}/{product['id']}", {"name": "Pixel"}),
        await sara.delete(f"{path}/{product['id']}"),
        await sara.post(f"{path}/{product['id']}/image", files={"file": ("a.png", PNG)}),
        await sara.post(f"{path}/import", files={"file": ("a.csv", b"name\nPixel")}),
    ):
        assert (response.status_code, response.json()["error"]) == (403, "forbidden")
    assert await names(omar, a) == ["iPhone 16"]


async def test_edit_knowledge_is_enough(people, a: str) -> None:
    lina = people("Lina")
    await add_member(a, lina, ["knowledge.edit"])
    assert await add(lina, a, "Pixel 10")


async def test_limit(omar: Person, a: str, session: AsyncSession) -> None:
    await add(omar, a, "One")
    await set_limits(session, UUID(a), {"products": 1}, set_by=None)
    await session.commit()
    response = await omar.post(f"/workspaces/{a}/products", {"name": "Two"})
    assert (response.status_code, response.json()["error"]) == (403, "limit_reached")
    assert response.json()["message"].startswith("You've reached 1 product.")
    assert await names(omar, a) == ["One"]


@pytest.mark.parametrize("q", ["ipone 16", "IPHONE", "phone 16", "mobiles"])
async def test_typo(omar: Person, a: str, q: str) -> None:
    await add(omar, a, "iPhone 16", category="Mobiles")
    await add(omar, a, "Leather bag")
    assert await names(omar, a, q=q) == ["iPhone 16"]


async def test_search_in_arabic(omar: Person, a: str) -> None:
    await add(omar, a, "غطاء هاتف")
    await add(omar, a, "Leather bag")
    assert await names(omar, a, q="هاتف") == ["غطاء هاتف"]


async def test_search_signs_are_only_text(omar: Person, a: str) -> None:
    await add(omar, a, "Leather bag")
    assert await names(omar, a, q="%") == []


async def test_category(omar: Person, a: str) -> None:
    await add(omar, a, "iPhone 16", category="Phones")
    await add(omar, a, "Leather bag", category="Bags")
    assert await names(omar, a, category="Bags") == ["Leather bag"]


async def test_pages(omar: Person, a: str) -> None:
    for number in range(52):
        await add(omar, a, f"Product {number:02}")
    first = (await omar.get(f"/workspaces/{a}/products")).json()
    second = (await omar.get(f"/workspaces/{a}/products", cursor=first["next_cursor"])).json()
    assert [len(first["items"]), len(second["items"])] == [50, 2]
    assert second["next_cursor"] is None
    listed = [item["name"] for item in first["items"] + second["items"]]
    assert listed == [f"Product {number:02}" for number in range(52)]


async def test_wrong_cursor(omar: Person, a: str) -> None:
    for cursor in ("x", "bnVsbA=="):
        response = await omar.get(f"/workspaces/{a}/products", cursor=cursor)
        assert response.status_code == 422


async def test_change_only_what_was_sent(omar: Person, a: str) -> None:
    product = await add(omar, a, "iPhone 16", price_aed="3199.00", category="Phones")
    path = f"/workspaces/{a}/products/{product['id']}"
    changed = (await omar.patch(path, {"price_aed": None})).json()
    assert changed == {**product, "price_aed": None}


async def test_name_cant_be_emptied(omar: Person, a: str) -> None:
    product = await add(omar, a, "iPhone 16")
    response = await omar.patch(f"/workspaces/{a}/products/{product['id']}", {"name": None})
    assert response.status_code == 422
    assert "name" in response.json()["fields"]


@pytest.mark.parametrize("price", ["-1", "1.234", "a lot"])
async def test_wrong_price(omar: Person, a: str, price: str) -> None:
    response = await omar.post(f"/workspaces/{a}/products", {"name": "A", "price_aed": price})
    assert response.status_code == 422


async def test_image(omar: Person, a: str) -> None:
    product = await add(omar, a, "iPhone 16")
    path = f"/workspaces/{a}/products/{product['id']}"
    first = await omar.post(f"{path}/image", files={"file": ("a.png", PNG)})
    assert first.status_code == 200, first.text
    link = first.json()["image_url"]
    assert (await omar.client.get(link)).content == PNG

    second = await omar.post(f"{path}/image", files={"file": ("b.png", PNG + b"2")})
    assert (await omar.client.get(second.json()["image_url"])).content == PNG + b"2"
    assert (await omar.client.get(link)).status_code == 404, "the old picture is deleted"

    await omar.delete(path)
    assert not list(get_storage().folder.glob(f"{a}/*"))


async def test_image_must_be_a_picture(omar: Person, a: str) -> None:
    product = await add(omar, a, "iPhone 16")
    response = await omar.post(
        f"/workspaces/{a}/products/{product['id']}/image", files={"file": ("a.pdf", b"%PDF-1")}
    )
    assert response.status_code == 422


async def test_other_business(omar: Person, a: str, bilal: Person, b: str) -> None:
    product = await add(bilal, b, "Oud")
    assert await names(omar, a, q="Oud") == []
    path = f"/workspaces/{a}/products/{product['id']}"
    assert (await omar.patch(path, {"name": "Mine"})).status_code == 404
    assert (await omar.delete(path)).status_code == 404
    image = await omar.post(f"{path}/image", files={"file": ("a.png", PNG)})
    assert image.status_code == 404
    assert (await omar.get(f"/workspaces/{b}/products")).status_code == 404
    assert await names(bilal, b) == ["Oud"]


async def test_unknown_product(omar: Person, a: str) -> None:
    assert (await omar.delete(f"/workspaces/{a}/products/{uuid4()}")).status_code == 404
