"""Scenarios: ai/products, CSV import."""

from uuid import UUID

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.modules.plans.service import set_limits
from tests.helpers import eventually
from tests.people import Person


async def upload(who: Person, wid: str, data: str | bytes):
    data = data.encode() if isinstance(data, str) else data
    return await who.post(
        f"/workspaces/{wid}/products/import", files={"file": ("products.csv", data)}
    )


async def imported(who: Person, wid: str, data: str | bytes) -> dict:
    """Uploads and waits for the result."""
    response = await upload(who, wid, data)
    assert response.status_code == 202, response.text
    path = f"/workspaces/{wid}/products/imports/{response.json()['import_id']}"
    result = {}

    async def finished() -> bool:
        result.update((await who.get(path)).json())
        return result["status"] != "running"

    await eventually(finished, timeout=20)
    return result


async def products(who: Person, wid: str) -> dict[str, dict]:
    response = await who.get(f"/workspaces/{wid}/products")
    return {item["name"]: item for item in response.json()["items"]}


async def test_mixed_file(omar: Person, a: str, workers: None) -> None:
    rows = [f"Product {number},10.50" for number in range(200)]
    for row in (10, 38, 75):
        rows[row] = f"Product {row},cheap"
    result = await imported(omar, a, "name,price\n" + "\n".join(rows))
    assert (result["status"], result["created"], result["updated"]) == ("done", 197, 0)
    assert result["failed"] == 3
    # Row 1 is the header, like in Excel.
    assert result["errors"] == [
        {"row": row + 2, "reason": "price isn't a number"} for row in (10, 38, 75)
    ]


async def test_every_reason(omar: Person, a: str, workers: None) -> None:
    result = await imported(
        omar,
        a,
        "name,price,description,category,enabled\n"
        ",1,,,\n"
        f"{'n' * 201},1,,,\n"
        "A,-1,,,\n"
        "B,1.234,,,\n"
        "C,1,,,maybe\n"
        f"D,1,{'d' * 2001},,\n",
    )
    assert [error["reason"] for error in result["errors"]] == [
        "name is missing",
        "name is longer than 200 characters",
        "price can't be below 0",
        "price has more than 2 decimals",
        "enabled must be yes or no",
        "description is longer than 2000 characters",
    ]
    assert result["created"] == 0


async def test_existing_name(omar: Person, a: str, workers: None) -> None:
    await omar.post(
        f"/workspaces/{a}/products",
        {"name": "iPhone 16", "price_aed": "3199", "category": "Phones"},
    )
    result = await imported(
        omar, a, "name,price,category,enabled\niphone 16,2999,,no\nPixel 10,,,\n"
    )
    assert (result["created"], result["updated"]) == (1, 1)
    listed = await products(omar, a)
    assert len(listed) == 2
    changed = listed["iphone 16"]
    assert (changed["price_aed"], changed["enabled"]) == ("2999.00", False)
    assert changed["category"] == "Phones", "an empty cell changes nothing"


async def test_same_name_twice_in_the_file(omar: Person, a: str, workers: None) -> None:
    result = await imported(omar, a, "name,price\nOud,10\nOud,20\n")
    assert (result["created"], result["updated"]) == (1, 1)
    assert (await products(omar, a))["Oud"]["price_aed"] == "20.00"


@pytest.mark.parametrize(
    "data",
    [
        "\ufeffName;Price;Enabled\r\nعطر;12.5;yes\r\n\r\n".encode(),
        'name,price\n"عطر",12.50\n'.encode(),
    ],
    ids=["Excel", "plain"],
)
async def test_excel_file(omar: Person, a: str, workers: None, data: bytes) -> None:
    result = await imported(omar, a, data)
    assert (result["created"], result["failed"]) == (1, 0)
    assert (await products(omar, a))["عطر"]["price_aed"] == "12.50"


async def test_over_limit(omar: Person, a: str, session: AsyncSession) -> None:
    await omar.post(f"/workspaces/{a}/products", {"name": "Old"})
    await set_limits(session, UUID(a), {"products": 121}, set_by=None)
    await session.commit()
    rows = "\n".join(["Old", *(f"New {number}" for number in range(300))])
    response = await upload(omar, a, f"name\n{rows}")
    assert (response.status_code, response.json()["error"]) == (403, "limit_reached")
    assert response.json()["message"] == (
        "This file adds 300 products, but you have room for 120. "
        "Shorten the file, or contact us to add more."
    )
    assert list(await products(omar, a)) == ["Old"]


@pytest.mark.parametrize(
    "data",
    [b"PK\x03\x04\xff\xfe excel", b"", b"title,cost\nA,1", b'name\n"open', b"\x00\x01"],
    ids=["xlsx", "empty", "no name column", "broken", "binary"],
)
async def test_not_a_csv(omar: Person, a: str, data: bytes) -> None:
    response = await upload(omar, a, data)
    assert response.status_code == 422
    assert "template" in response.json()["message"]


async def test_the_template_works(omar: Person, a: str, workers: None) -> None:
    template = await omar.get(f"/workspaces/{a}/products/import-template.csv")
    assert template.headers["content-type"].startswith("text/csv")
    result = await imported(omar, a, template.content)
    assert (result["created"], result["failed"]) == (1, 0)


async def test_the_uploaded_file_is_deleted_afterwards(omar: Person, a: str, workers: None) -> None:
    await imported(omar, a, "name\nOud")
    await eventually(lambda: not list(get_storage().folder.glob(f"{a}/*")))


async def test_other_business(omar: Person, a: str, bilal: Person, b: str, workers: None) -> None:
    import_id = (await upload(bilal, b, "name\nOud")).json()["import_id"]
    path = f"/workspaces/{a}/products/imports/{import_id}"
    assert (await omar.get(path)).status_code == 404
