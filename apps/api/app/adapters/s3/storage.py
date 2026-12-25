import hashlib
import hmac
from datetime import UTC, datetime
from urllib.parse import quote, urlencode, urlsplit

import httpx

from app.ports.storage import Storage


def sign_url(
    method: str,
    url: str,
    *,
    key_id: str,
    secret: str,
    region: str,
    seconds: int,
    now: datetime | None = None,
) -> str:
    """A signed S3 link ("Signature Version 4", query parameters).

    Why by hand: it is this one function; the AWS library is large and not async.
    """
    now = now or datetime.now(UTC)
    time, day = now.strftime("%Y%m%dT%H%M%SZ"), now.strftime("%Y%m%d")
    scope = f"{day}/{region}/s3/aws4_request"
    parts = urlsplit(url)
    query = urlencode(
        {
            "X-Amz-Algorithm": "AWS4-HMAC-SHA256",
            "X-Amz-Credential": f"{key_id}/{scope}",
            "X-Amz-Date": time,
            "X-Amz-Expires": seconds,
            "X-Amz-SignedHeaders": "host",
        },
        quote_via=quote,
        safe="",
    )
    request = "\n".join(
        [method, parts.path, query, f"host:{parts.netloc}", "", "host", "UNSIGNED-PAYLOAD"]
    )
    text = "\n".join(
        ["AWS4-HMAC-SHA256", time, scope, hashlib.sha256(request.encode()).hexdigest()]
    )
    key = f"AWS4{secret}".encode()
    for part in (day, region, "s3", "aws4_request"):
        key = hmac.new(key, part.encode(), hashlib.sha256).digest()
    signature = hmac.new(key, text.encode(), hashlib.sha256).hexdigest()
    return f"{url}?{query}&X-Amz-Signature={signature}"


class S3Storage(Storage):
    """Any storage that speaks S3; Supabase Storage for now."""

    def __init__(
        self,
        endpoint: str,
        region: str,
        bucket: str,
        key_id: str,
        secret: str,
        link_seconds: int,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.base_url = f"{endpoint.rstrip('/')}/{bucket}"
        self.region = region
        self.key_id = key_id
        self.secret = secret
        self.link_seconds = link_seconds
        self.transport = transport

    def _signed(self, method: str, key: str, seconds: int) -> str:
        return sign_url(
            method,
            f"{self.base_url}/{quote(key)}",
            key_id=self.key_id,
            secret=self.secret,
            region=self.region,
            seconds=seconds,
        )

    async def _call(self, method: str, key: str, **options: object) -> httpx.Response:
        async with httpx.AsyncClient(transport=self.transport, timeout=60) as client:
            response = await client.request(method, self._signed(method, key, 60), **options)
        if response.is_error:
            # Not `raise_for_status`: its text holds the signed link, and errors are logged.
            raise RuntimeError(f"Storage answered {response.status_code} to {method}")
        return response

    async def save(self, key: str, data: bytes, mime: str) -> None:
        await self._call("PUT", key, content=data, headers={"Content-Type": mime})

    async def read(self, key: str) -> bytes:
        return (await self._call("GET", key)).content

    async def delete(self, key: str) -> None:
        await self._call("DELETE", key)

    def url(self, key: str) -> str:
        return self._signed("GET", key, self.link_seconds)
