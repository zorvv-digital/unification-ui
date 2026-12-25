"""Scenarios: ai/instructions."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.plans.service import set_limits
from tests.people import Person

FAQ = {"name": "FAQ", "description": "Common questions", "body": "We open at 10."}


async def test_created(omar: Person, a: str) -> None:
    path = f"/workspaces/{a}/instructions"
    response = await omar.post(path, FAQ)
    assert response.status_code == 201, response.text
    assert response.json().items() >= FAQ.items()
    assert (await omar.get(path)).json()["items"] == [response.json()]


async def test_change(omar: Person, a: str) -> None:
    path = f"/workspaces/{a}/instructions"
    before = (await omar.post(path, FAQ)).json()
    after = (await omar.patch(f"{path}/{before['id']}", {"body": "We open at 9."})).json()
    assert (after["name"], after["body"]) == ("FAQ", "We open at 9.")
    assert after["updated_at"] > before["updated_at"]


async def test_duplicate_name(omar: Person, a: str) -> None:
    path = f"/workspaces/{a}/instructions"
    await omar.post(path, FAQ)
    other = (await omar.post(path, FAQ | {"name": "Delivery"})).json()
    for response in (
        await omar.post(path, FAQ | {"name": "faq"}),
        await omar.patch(f"{path}/{other['id']}", {"name": "faq"}),
    ):
        assert response.status_code == 422
        assert "name" in response.json()["fields"]
    assert (await omar.patch(f"{path}/{other['id']}", {"name": "delivery"})).status_code == 200


async def test_limit(omar: Person, a: str, session: AsyncSession) -> None:
    await set_limits(session, UUID(a), {"instructions": 1}, set_by=None)
    await session.commit()
    path = f"/workspaces/{a}/instructions"
    await omar.post(path, FAQ)
    response = await omar.post(path, FAQ | {"name": "Delivery"})
    assert (response.status_code, response.json()["error"]) == (403, "limit_reached")


async def test_no_permission(sara: Person, omar: Person, a: str) -> None:
    path = f"/workspaces/{a}/instructions"
    faq = (await omar.post(path, FAQ)).json()
    assert (await sara.post(path, FAQ | {"name": "B"})).status_code == 403
    assert (await sara.patch(f"{path}/{faq['id']}", {"name": "B"})).status_code == 403
    assert (await sara.delete(f"{path}/{faq['id']}")).status_code == 403
    assert (await sara.get(path)).json()["items"] == [faq]


async def test_delete(omar: Person, a: str) -> None:
    path = f"/workspaces/{a}/instructions"
    faq = (await omar.post(path, FAQ)).json()
    assert (await omar.delete(f"{path}/{faq['id']}")).status_code == 204
    assert (await omar.get(path)).json()["items"] == []


async def test_other_business(omar: Person, a: str, bilal: Person, b: str) -> None:
    faq = (await bilal.post(f"/workspaces/{b}/instructions", FAQ)).json()
    path = f"/workspaces/{a}/instructions"
    assert (await omar.get(path)).json()["items"] == []
    assert (await omar.patch(f"{path}/{faq['id']}", {"name": "Mine"})).status_code == 404
    assert (await omar.delete(f"{path}/{faq['id']}")).status_code == 404
    assert (await omar.post(path, FAQ)).status_code == 201, "names are per business"
