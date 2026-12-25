"""Scenarios: ai/files-library."""

from uuid import UUID

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.modules.plans.service import set_limits
from tests.people import Person

PDF = b"%PDF-1.7 list"


async def upload(who: Person, wid: str, name: str = "Price list 2026.pdf", data: bytes = PDF):
    return await who.post(f"/workspaces/{wid}/files", files={"file": (name, data)})


async def files(who: Person, wid: str) -> list[dict]:
    return (await who.get(f"/workspaces/{wid}/files")).json()["items"]


async def test_default_name(omar: Person, a: str) -> None:
    response = await upload(omar, a)
    assert response.status_code == 201, response.text
    file = response.json()
    assert (file["name"], file["mime"]) == ("Price list 2026", "application/pdf")
    assert file["size_bytes"] == len(PDF)
    assert (await omar.client.get(file["url"])).content == PDF
    assert [item["id"] for item in await files(omar, a)] == [file["id"]]


async def test_too_big(omar: Person, a: str) -> None:
    image = b"\x89PNG\r\n\x1a\n" + bytes(7 * 1024 * 1024 - 8)
    response = await upload(omar, a, "shop.png", image)
    assert response.status_code == 413
    assert response.json()["message"] == "This image is 7 MB. Images can be up to 5 MB."


async def test_fake_type(omar: Person, a: str) -> None:
    response = await upload(omar, a, "list.pdf", b"MZ a program")
    assert response.status_code == 422
    assert await files(omar, a) == []


async def test_rename(omar: Person, a: str) -> None:
    file = (await upload(omar, a)).json()
    path = f"/workspaces/{a}/files/{file['id']}"
    assert (await omar.patch(path, {"name": " Prices "})).json()["name"] == "Prices"
    assert (await files(omar, a))[0]["name"] == "Prices"
    assert (await omar.patch(path, {"name": "  "})).status_code == 422


async def test_delete(omar: Person, a: str) -> None:
    file = (await upload(omar, a)).json()
    assert (await omar.delete(f"/workspaces/{a}/files/{file['id']}")).status_code == 204
    assert await files(omar, a) == []
    assert (await omar.client.get(file["url"])).status_code == 404


async def test_limit(omar: Person, a: str, session: AsyncSession) -> None:
    await set_limits(session, UUID(a), {"files": 1}, set_by=None)
    await session.commit()
    await upload(omar, a)
    response = await upload(omar, a)
    assert (response.status_code, response.json()["error"]) == (403, "limit_reached")
    assert len(list(get_storage().folder.glob(f"{a}/*"))) == 1, "the refused file isn't kept"


async def test_no_permission(sara: Person, omar: Person, a: str) -> None:
    file = (await upload(omar, a)).json()
    path = f"/workspaces/{a}/files/{file['id']}"
    assert (await upload(sara, a)).status_code == 403
    assert (await sara.patch(path, {"name": "Mine"})).status_code == 403
    assert (await sara.delete(path)).status_code == 403
    assert [item["name"] for item in await files(sara, a)] == ["Price list 2026"]


@pytest.mark.usefixtures("a")
async def test_other_business(omar: Person, a: str, bilal: Person, b: str) -> None:
    file = (await upload(bilal, b)).json()
    path = f"/workspaces/{a}/files/{file['id']}"
    assert (await omar.patch(path, {"name": "Mine"})).status_code == 404
    assert (await omar.delete(path)).status_code == 404
    assert await files(omar, a) == []
    assert len(await files(bilal, b)) == 1
