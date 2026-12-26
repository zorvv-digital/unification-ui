"""Demo data: a small shop with a team, chats, contacts and knowledge (`python -m app.dev demo`).

It calls the running API like the web app does, so the data is made by the real rules.
"""

import argparse
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.service import add_test_agent
from app.modules.identity.access import STANDARD_PERMISSIONS
from app.modules.identity.models import Membership

NAME = "Demo Mobiles"
OMAR, SARA = "omar@example.com", "sara@example.com"

# channel, customer, days ago, text
CUSTOMERS = [
    ("whatsapp", "Khalid", 0.01, "Is the iPhone 16 available in blue?"),
    ("instagram", "Lina", 0.05, "How much is delivery to Sharjah?"),
    ("messenger", "Joseph", 0.2, "Do you take old phones?"),
    ("whatsapp", "نورة", 0.5, "مرحبا، هل يوجد تقسيط؟"),
    ("instagram", "Aisha", 2, "Can I pay when it arrives?"),
    ("whatsapp", "Rahul", 3, "Thanks, I'll come by the shop."),
    ("messenger", "Maria", 9, "Are you open on Friday?"),
]
PRODUCTS = [
    ("iPhone 16", "3199.00", "Phones", "128 GB"),
    ("iPhone 16 Pro", "4299.00", "Phones", "256 GB"),
    ("Pixel 10", "2599.00", "Phones", None),
    ("Galaxy S26", "3099.00", "Phones", "256 GB"),
    ("USB-C charger", "79.00", "Accessories", "30 W"),
    ("غطاء هاتف", None, "Accessories", None),
]
QUICK_REPLIES = [
    ("Delivery", "We deliver in all Emirates within 2 days. It costs AED 20."),
    ("Opening hours", "We're open every day from 10 AM to 10 PM."),
]

Call = Callable[..., Awaitable[Any]]
AddMessage = Callable[[AsyncSession, argparse.Namespace], Awaitable[None]]


async def _log_in(client: httpx.AsyncClient, email: str) -> tuple[Call, str]:
    """Calls as this person, and their id."""
    answer = await client.post("/local-login/google", json={"email": email})
    answer.raise_for_status()
    headers = {"Authorization": f"Bearer {answer.json()['access_token']}"}

    async def call(method: str, path: str, body: dict | None = None) -> Any:
        response = await client.request(method, path, json=body, headers=headers)
        response.raise_for_status()
        return response.json() if response.content else None

    return call, (await call("GET", "/me"))["user"]["id"]


async def make_demo(
    client: httpx.AsyncClient, session: AsyncSession, add_message: AddMessage
) -> str | None:
    """Returns the id of the new business; `None` when the demo is already there."""
    omar, _ = await _log_in(client, OMAR)
    sara, sara_id = await _log_in(client, SARA)
    if any(w["name"] == NAME for w in (await omar("GET", "/me"))["workspaces"]):
        return None
    business = await omar("POST", "/workspaces", {"name": NAME, "accepted_terms": True})
    wid, base = business["id"], f"/workspaces/{business['id']}"
    session.add(
        Membership(
            workspace_id=UUID(wid),
            user_id=UUID(sara_id),
            role="sales",
            permissions=STANDARD_PERMISSIONS,
        )
    )
    await session.commit()

    city = await omar("POST", f"{base}/contact-fields", {"label": "City"})
    contact = {"name": "Fatima", "phone": "050 000 0001", "agreed_to_offers": True}
    fatima = await omar("POST", f"{base}/contacts", contact)
    details = {"fields": {city["id"]: "Dubai"}, "birthday": "1995-08-01"}
    await omar("PATCH", f"{base}/contacts/{fatima['id']}", details)

    phones = []
    for name, price, category, description in PRODUCTS:
        body = {"name": name, "price_aed": price, "category": category, "description": description}
        product = await omar("POST", f"{base}/products", body)
        if category == "Phones":
            phones.append(product["id"])
    offer = {
        "title": "Weekend offer",
        "description": "10% off every phone",
        "discount_type": "percent",
        "discount_value": "10",
        "valid_to": str((datetime.now(UTC) + timedelta(days=7)).date()),
        "policy": "Not together with other offers.",
        "all_products": False,
        "product_ids": phones,
    }
    await omar("POST", f"{base}/offers", offer)
    instruction = {
        "name": "Monthly payment",
        "description": "When a customer asks about paying monthly",
        "body": "We offer 3, 6 and 12 months with most banks. Ask which bank they use.",
    }
    await omar("POST", f"{base}/instructions", instruction)
    await add_test_agent(session, UUID(wid))
    for title, body in QUICK_REPLIES:
        await omar("POST", f"{base}/quick-replies", {"title": title, "body": body})
    for channel, customer, days_ago, text in CUSTOMERS:
        await add_message(
            session,
            argparse.Namespace(
                business=UUID(wid),
                channel=channel,
                customer=customer,
                days_ago=days_ago,
                text=text,
                image=None,
            ),
        )
    return wid
