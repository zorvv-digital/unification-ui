"""Connecting accounts: Embedded Signup, Business Login for Instagram, Facebook Login."""

from collections.abc import Awaitable
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from urllib.parse import urlencode

from app.adapters.meta.client import MetaClient
from app.ports.channel import (
    Account,
    ChannelUnavailable,
    MetaError,
    RateLimited,
    RecipientInvalid,
    TokenInvalid,
)
from app.ports.connector import (
    ChannelConnector,
    CodeInvalid,
    FacebookPage,
    InstagramAccount,
    WhatsAppNumber,
)

_NUMBER_FIELDS = "id,display_phone_number,verified_name,quality_rating,is_on_biz_app"
# What Meta sends us. WhatsApp's list is a setting of our Meta app.
_FIELDS = {
    "instagram": "messages,messaging_postbacks,messaging_seen,message_reactions",
    "messenger": "messages,messaging_postbacks,message_echoes,message_deliveries,message_reads",
}


async def _use_code(call: Awaitable[dict[str, Any]]) -> dict[str, Any]:
    try:
        return await call
    except (ChannelUnavailable, RateLimited):
        raise
    except (MetaError, TokenInvalid, RecipientInvalid) as exc:
        raise CodeInvalid(str(exc)) from exc


def _ends_at(answer: dict[str, Any]) -> datetime:
    return datetime.now(UTC) + timedelta(seconds=int(answer["expires_in"]))


def _number(row: dict[str, Any]) -> WhatsAppNumber:
    return WhatsAppNumber(
        id=row["id"],
        name=row.get("verified_name") or row["display_phone_number"],
        phone=row["display_phone_number"],
        quality_rating=row.get("quality_rating"),
        in_phone_app=bool(row.get("is_on_biz_app")),
    )


class MetaConnector(ChannelConnector):
    def __init__(
        self,
        client: MetaClient,
        *,
        app_id: str,
        app_secret: str,
        wa_config_id: str,
        fb_login_config_id: str,
        instagram_app_id: str,
        instagram_app_secret: str,
        instagram_callback: str,
    ) -> None:
        self.client = client
        self.app = {"client_id": app_id, "client_secret": app_secret}
        self.config = {
            "app_id": app_id,
            "graph_version": client.version,
            "wa_config_id": wa_config_id,
            "fb_login_config_id": fb_login_config_id,
        }
        self.instagram_app = {"client_id": instagram_app_id, "client_secret": instagram_app_secret}
        self.instagram_callback = instagram_callback

    def web_config(self) -> dict[str, str]:
        return self.config

    # WhatsApp

    async def whatsapp_token(self, code: str) -> str:
        url = self.client.facebook("oauth/access_token")
        answer = await _use_code(self.client.get(url, **self.app, code=code))
        return answer["access_token"]

    async def whatsapp_number(self, token: str, phone_number_id: str) -> WhatsAppNumber:
        url = self.client.facebook(phone_number_id)
        return _number(await self.client.get(url, token, fields=_NUMBER_FIELDS))

    async def whatsapp_numbers(self, token: str, waba_id: str) -> list[WhatsAppNumber]:
        url = self.client.facebook(f"{waba_id}/phone_numbers")
        return [_number(row) for row in await self._all(url, token, fields=_NUMBER_FIELDS)]

    async def register_number(self, account: Account, pin: str) -> None:
        url = self.client.facebook(f"{account.external_id}/register")
        await self.client.post(
            url, account.token, json={"messaging_product": "whatsapp", "pin": pin}
        )

    async def start_import(self, account: Account, what: Literal["contacts", "history"]) -> None:
        sync_type = "smb_app_state_sync" if what == "contacts" else "history"
        await self.client.post(
            self.client.facebook(f"{account.external_id}/smb_app_data"),
            account.token,
            json={"messaging_product": "whatsapp", "sync_type": sync_type},
        )

    # Instagram

    def instagram_login_url(self, state: str) -> str:
        query = {
            "client_id": self.instagram_app["client_id"],
            "redirect_uri": self.instagram_callback,
            "response_type": "code",
            "scope": "instagram_business_basic,instagram_business_manage_messages",
            "state": state,
        }
        return f"https://www.instagram.com/oauth/authorize?{urlencode(query)}"

    async def instagram_account(self, code: str) -> InstagramAccount:
        form = {
            **self.instagram_app,
            "grant_type": "authorization_code",
            "redirect_uri": self.instagram_callback,
            "code": code.removesuffix("#_"),  # Instagram adds it
        }
        url = "https://api.instagram.com/oauth/access_token"
        answer = await _use_code(self.client.post(url, data=form))
        short = answer["data"][0] if "data" in answer else answer
        long = await self.client.get(
            f"{self.client.INSTAGRAM}/access_token",
            grant_type="ig_exchange_token",
            client_secret=self.instagram_app["client_secret"],
            access_token=short["access_token"],
        )
        me = await self.client.get(
            self.client.instagram("me"), long["access_token"], fields="id,user_id,username,name"
        )
        return InstagramAccount(
            id=str(me["user_id"]),  # the one in webhooks; `id` belongs to our app only
            username=me["username"],
            person_id=str(me.get("id") or short["user_id"]),
            token=long["access_token"],
            token_expires_at=_ends_at(long),
        )

    async def refresh_instagram_token(self, token: str) -> tuple[str, datetime]:
        url = f"{self.client.INSTAGRAM}/refresh_access_token"
        answer = await self.client.get(url, grant_type="ig_refresh_token", access_token=token)
        return answer["access_token"], _ends_at(answer)

    # Messenger

    async def facebook_pages(self, code: str) -> tuple[str, list[FacebookPage]]:
        url = self.client.facebook("oauth/access_token")
        # A code from Meta's popup (not from a redirect) goes with an empty redirect address.
        short = await _use_code(self.client.get(url, **self.app, redirect_uri="", code=code))
        # Page tokens made from a long-lived token have no end date.
        long = await self.client.get(
            url,
            **self.app,
            grant_type="fb_exchange_token",
            fb_exchange_token=short["access_token"],
        )
        token = long["access_token"]
        me = await self.client.get(self.client.facebook("me"), token, fields="id")
        rows = await self._all(
            self.client.facebook("me/accounts"), token, fields="id,name,access_token,picture"
        )
        pages = [
            FacebookPage(
                id=row["id"],
                name=row["name"],
                token=row["access_token"],
                picture_url=row.get("picture", {}).get("data", {}).get("url"),
            )
            for row in rows
            if "access_token" in row  # without it this person can't manage the Page's messages
        ]
        return me["id"], pages

    async def _all(self, url: str, token: str, **params: Any) -> list[dict[str, Any]]:
        """Every page of a list."""
        rows: list[dict[str, Any]] = []
        while True:
            answer = await self.client.get(url, token, limit=100, **params)
            rows += answer.get("data", [])
            paging = answer.get("paging", {})
            if not paging.get("next"):
                return rows
            params["after"] = paging["cursors"]["after"]

    # Webhooks of one account

    def _subscriptions(self, account: Account) -> str:
        if account.type == "instagram":
            return self.client.instagram("me/subscribed_apps")
        id = account.waba_id if account.type == "whatsapp" else account.external_id
        return self.client.facebook(f"{id}/subscribed_apps")

    async def subscribe(self, account: Account) -> None:
        fields = _FIELDS.get(account.type)
        params = {"subscribed_fields": fields} if fields else {}
        await self.client.post(self._subscriptions(account), account.token, params=params)

    async def is_subscribed(self, account: Account) -> bool:
        answer = await self.client.get(self._subscriptions(account), account.token)
        apps = [row.get("whatsapp_business_api_data", row) for row in answer.get("data", [])]
        if account.type == "instagram":
            # Its token sees only our own app, and the documentation doesn't show which id it gives.
            return bool(apps)
        return any(str(app.get("id")) == self.app["client_id"] for app in apps)

    async def unsubscribe(self, account: Account) -> None:
        await self.client.delete(self._subscriptions(account), account.token)
