"""Calls to Meta's Graph API: one place for the address, the token, retries and errors."""

import logging
from typing import Any

import httpx

from app.ports.channel import (
    ChannelError,
    ChannelUnavailable,
    MetaError,
    PermissionMissing,
    RateLimited,
    RecipientInvalid,
    TokenInvalid,
    WindowClosed,
)

log = logging.getLogger(__name__)

# (code, subcode); a missing subcode counts for the whole code.
_WINDOW = {(131047, None), (10, 2018278), (10, 2534022)}
_RECIPIENT = {(131026, None), (131021, None), (131030, None), (551, None), (100, 2018001)}
_BUSY = {4, 17, 32, 613, 80007, 130429, 131056}
_DOWN = {2, 131016, 133004}
_NOT_ALLOWED = {3, 10, 131005, *range(200, 300)}


def error_for(status: int, code: int | None, subcode: int | None, text: str) -> ChannelError:
    """Meta's numbers in our words."""
    ways = {(code, None), (code, subcode)}
    message = f"{text} (Meta error {code or status})"
    if code == 190:
        return TokenInvalid(message)
    if ways & _WINDOW:
        return WindowClosed(message)
    if ways & _RECIPIENT:
        return RecipientInvalid(message)
    if code in _BUSY or status == 429:
        return RateLimited(message)
    if code in _DOWN or status >= 500:
        return ChannelUnavailable(message)
    if code in _NOT_ALLOWED:
        return PermissionMissing(message)
    return MetaError(message)


def _error_of(response: httpx.Response) -> ChannelError:
    try:
        error = response.json()["error"]
        text = error.get("error_user_msg") or error.get("message") or "Refused"
        return error_for(response.status_code, error.get("code"), error.get("error_subcode"), text)
    except (ValueError, KeyError, TypeError, AttributeError):
        return error_for(response.status_code, None, None, "Refused")


class MetaClient:
    FACEBOOK = "https://graph.facebook.com"
    INSTAGRAM = "https://graph.instagram.com"

    def __init__(
        self,
        version: str,
        *,
        retries: int,
        timeout: float,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.version = version
        self.retries = retries
        self.timeout = timeout
        self.transport = transport

    def facebook(self, path: str) -> str:
        return f"{self.FACEBOOK}/{self.version}/{path}"

    def instagram(self, path: str) -> str:
        return f"{self.INSTAGRAM}/{self.version}/{path}"

    async def get(self, url: str, token: str | None = None, **params: Any) -> dict[str, Any]:
        return (await self._call("GET", url, token, params=params)).json()

    async def post(self, url: str, token: str | None = None, **options: Any) -> dict[str, Any]:
        return (await self._call("POST", url, token, **options)).json()

    async def delete(self, url: str, token: str) -> None:
        await self._call("DELETE", url, token)

    async def download(self, url: str, token: str | None = None) -> tuple[bytes, str]:
        response = await self._call("GET", url, token, follow_redirects=True)
        return response.content, response.headers.get("content-type", "application/octet-stream")

    async def send(self, url: str, token: str, body: dict[str, Any]) -> dict[str, Any]:
        """For messages: never tried twice here, because the first one may have arrived.

        No answer raises httpx's own error and not a `ChannelError`: nobody knows what happened.
        """
        try:
            response = await self._once("POST", url, token, json=body)
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout) as exc:
            raise ChannelUnavailable(type(exc).__name__) from exc  # it never left
        if response.is_error:
            raise _error_of(response)
        return response.json()

    async def _call(
        self, method: str, url: str, token: str | None, **options: Any
    ) -> httpx.Response:
        for tries_left in range(self.retries, -1, -1):
            try:
                response = await self._once(method, url, token, **options)
                if response.is_success:
                    return response
                error = _error_of(response)
            except httpx.TransportError as exc:
                error = ChannelUnavailable(type(exc).__name__)
            if not isinstance(error, ChannelUnavailable) or not tries_left:
                raise error
            log.warning("Meta: %s, trying again", error)
        raise AssertionError

    async def _once(self, method: str, url: str, token: str | None, **options: Any):
        follow = options.pop("follow_redirects", False)
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        async with httpx.AsyncClient(
            transport=self.transport, timeout=self.timeout, follow_redirects=follow
        ) as client:
            return await client.request(method, url, headers=headers, **options)
