"""What the AI finds and may send."""

import json
from datetime import UTC, datetime, timedelta

import pytest

from app.modules.ai.tools import FileToSend, ToolContext
from app.modules.knowledge.tools import _note_file
from tests.ai import use_tool
from tests.people import Person

PDF = b"%PDF-1.7 prices"
PNG = b"\x89PNG\r\n\x1a\n picture"
TODAY = datetime.now(UTC).date()


async def add(who: Person, wid: str, path: str, body: dict | None = None, **options) -> dict:
    answer = await who.post(f"/workspaces/{wid}/{path}", body, **options)
    assert answer.is_success, answer.text
    return answer.json()


async def products(wid: str, query: str, category: str | None = None) -> list[dict]:
    text, _ = await use_tool(wid, "search_products", query=query, category=category)
    return json.loads(text)["products"]


async def offers(wid: str, product_id: str | None = None) -> list[dict]:
    text, _ = await use_tool(wid, "find_offers", product_id=product_id)
    return json.loads(text)["offers"]


def offer(title: str = "Eid offer", **more) -> dict:
    return {
        "title": title,
        "description": "For everyone",
        "discount_type": "percent",
        "discount_value": "10",
        "valid_from": str(TODAY - timedelta(days=3)),
        "valid_to": str(TODAY + timedelta(days=3)),
    } | more


# Products


async def test_added(omar: Person, a: str) -> None:
    phone = {
        "name": "iPhone 16",
        "price_aed": "3199",
        "category": "Phones",
        "description": "128 GB",
    }
    product = await add(omar, a, "products", phone)
    assert await products(a, "iphone") == [
        {
            "id": product["id"],
            "name": "iPhone 16",
            "price_aed": "3199.00",
            "category": "Phones",
            "description": "128 GB",
            "has_image": False,
        }
    ]


async def test_typo(omar: Person, a: str) -> None:
    await add(omar, a, "products", {"name": "iPhone 16"})
    assert [p["name"] for p in await products(a, "ipone 16")] == ["iPhone 16"]


async def test_best_match_first_and_at_most_5(omar: Person, a: str) -> None:
    for number in range(10, 17):
        await add(omar, a, "products", {"name": f"iPhone {number}", "category": "Phones"})
    await add(omar, a, "products", {"name": "Case for iPhone 16", "category": "Accessories"})
    found = await products(a, "iphone 16")
    assert len(found) == 5
    assert {found[0]["name"], found[1]["name"]} == {"iPhone 16", "Case for iPhone 16"}
    assert [p["name"] for p in await products(a, "", "accessories")] == ["Case for iPhone 16"]


async def test_switched_off(omar: Person, a: str) -> None:
    product = await add(omar, a, "products", {"name": "iPhone 16", "enabled": False})
    assert await products(a, "iPhone") == []
    result, context = await use_tool(a, "send_product_image", product_id=product["id"])
    assert (result, context.files) == ("not found", [])


async def test_no_price(omar: Person, a: str) -> None:
    await add(omar, a, "products", {"name": "iPhone 16"})
    assert (await products(a, "iPhone"))[0]["price_aed"] is None


async def test_product_image(omar: Person, a: str) -> None:
    product = await add(omar, a, "products", {"name": "Blue case"})
    result, context = await use_tool(a, "send_product_image", product_id=product["id"])
    assert (result, context.files) == ("not found", [])
    await add(omar, a, f"products/{product['id']}/image", files={"file": ("a.png", PNG)})
    assert (await products(a, "case"))[0]["has_image"]
    _, context = await use_tool(a, "send_product_image", product_id=product["id"])
    [file] = context.files
    assert (file.mime, file.filename) == ("image/png", "Blue case.png")


# Files


async def test_price_list(omar: Person, a: str) -> None:
    file = await add(omar, a, "files", files={"file": ("Price list.pdf", PDF)})
    result, context = await use_tool(a, "send_file", file_id=file["id"])
    assert "sent" in result
    [noted] = context.files
    assert (noted.mime, noted.filename) == ("application/pdf", "Price list.pdf")


async def test_doesnt_exist(omar: Person, a: str) -> None:
    file = await add(omar, a, "files", files={"file": ("Price list.pdf", PDF)})
    assert (await omar.delete(f"/workspaces/{a}/files/{file['id']}")).is_success
    for id in (file["id"], "price list"):
        result, context = await use_tool(a, "send_file", file_id=id)
        assert (result, context.files) == ("not found", [])


# Instructions


async def test_relevant(omar: Person, a: str) -> None:
    faq = {"name": "FAQ", "description": "Delivery, returns", "body": "Delivery costs AED 20."}
    await add(omar, a, "instructions", faq)
    result, _ = await use_tool(a, "read_instruction", name=" faq")
    assert json.loads(result) == {"text": "Delivery costs AED 20."}
    assert (await use_tool(a, "read_instruction", name="Other"))[0] == "not found"


# Offers


async def test_for_some_products(omar: Person, a: str) -> None:
    phone = await add(omar, a, "products", {"name": "iPhone 16"})
    case = await add(omar, a, "products", {"name": "Case"})
    only = {"all_products": False, "product_ids": [phone["id"]]}
    await add(omar, a, "offers", offer(**only))
    [found] = await offers(a, phone["id"])
    assert (found["discount"], found["for"]) == ("10%", ["iPhone 16"])
    assert await offers(a, case["id"]) == []
    assert [o["title"] for o in await offers(a)] == ["Eid offer"]


async def test_products_of_an_offer_that_are_off(omar: Person, a: str) -> None:
    phone = await add(omar, a, "products", {"name": "iPhone 16", "enabled": False})
    await add(omar, a, "offers", offer(all_products=False, product_ids=[phone["id"]]))
    await add(omar, a, "offers", offer("For all"))
    assert [o["title"] for o in await offers(a)] == ["For all"]
    assert await offers(a, phone["id"]) == []


@pytest.mark.parametrize(
    "more",
    [
        {"valid_to": str(TODAY - timedelta(days=2))},
        {"valid_from": str(TODAY + timedelta(days=2))},
        {"enabled": False},
    ],
    ids=["expired", "not started", "off"],
)
async def test_expired(omar: Person, a: str, more: dict) -> None:
    await add(omar, a, "offers", offer(**more))
    assert await offers(a) == []


async def test_customer_invents_one(a: str) -> None:
    """There is nothing that the AI could confirm. What it then says needs a real AI."""
    assert await offers(a) == []


async def test_policy(omar: Person, a: str) -> None:
    await add(omar, a, "offers", offer(discount_type="aed", policy="Not with other offers."))
    [found] = await offers(a)
    assert found["discount"] == "AED 10.00"
    assert found["policy_tell_only_if_asked"] == "Not with other offers."


# All of them


async def test_other_business(omar: Person, a: str, bilal: Person, b: str) -> None:
    product = await add(bilal, b, "products", {"name": "iPhone 16", "category": "Phones"})
    await add(bilal, b, f"products/{product['id']}/image", files={"file": ("a.png", PNG)})
    file = await add(bilal, b, "files", files={"file": ("Price list.pdf", PDF)})
    await add(bilal, b, "instructions", {"name": "FAQ", "description": "x", "body": "secret"})
    await add(bilal, b, "offers", offer())
    assert await products(a, "iPhone") == []
    assert await offers(a) == []
    assert await offers(a, product["id"]) == []
    for name, arguments in (
        ("send_file", {"file_id": file["id"]}),
        ("send_product_image", {"product_id": product["id"]}),
        ("read_instruction", {"name": "FAQ"}),
    ):
        result, context = await use_tool(a, name, **arguments)
        assert (result, context.files) == ("not found", []), name


async def test_not_too_many_files(a: str) -> None:
    context = ToolContext(a, "Asia/Dubai")
    files = [FileToSend(str(n), "application/pdf", "x.pdf") for n in range(4)]
    assert "sent together" in _note_file(context, files[0])
    assert "sent together" in _note_file(context, files[0])
    assert len(context.files) == 1
    for file in files:
        last = _note_file(context, file)
    assert "too many" in last
    assert len(context.files) == 3
