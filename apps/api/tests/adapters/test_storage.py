from datetime import UTC, datetime

import httpx
import pytest

from app.adapters.local.storage import LocalStorage
from app.adapters.registry import get_storage
from app.adapters.s3.storage import S3Storage, sign_url


async def test_a_signed_link_opens_the_file(client: httpx.AsyncClient) -> None:
    storage = get_storage()
    await storage.save("w1/a.png", b"picture", "image/png")
    response = await client.get(storage.url("w1/a.png"))
    assert (response.status_code, response.content) == (200, b"picture")
    assert response.headers["content-type"] == "image/png"


async def test_a_link_works_only_for_its_own_file(client: httpx.AsyncClient) -> None:
    storage = get_storage()
    await storage.save("w1/a.png", b"a", "image/png")
    await storage.save("w2/b.png", b"b", "image/png")
    link = storage.url("w1/a.png").replace("w1/a.png", "w2/b.png")
    assert (await client.get(link)).status_code == 404


async def test_a_link_stops_after_its_time(client: httpx.AsyncClient) -> None:
    storage = get_storage()
    old = LocalStorage(storage.folder, storage.api_url, storage.key.decode(), link_seconds=-1)
    await storage.save("w1/a.png", b"a", "image/png")
    assert (await client.get(old.url("w1/a.png"))).status_code == 404


async def test_delete_twice() -> None:
    storage = get_storage()
    await storage.save("w1/a.png", b"a", "image/png")
    await storage.delete("w1/a.png")
    await storage.delete("w1/a.png")
    with pytest.raises(FileNotFoundError):
        await storage.read("w1/a.png")


async def test_a_key_cant_leave_the_folder() -> None:
    with pytest.raises(ValueError):
        await get_storage().read("../secret")


def test_s3_signature() -> None:
    """The worked example of the AWS documentation; the keys are AWS's public example keys."""
    url = sign_url(
        "GET",
        "https://examplebucket.s3.amazonaws.com/test.txt",
        key_id="AKIAIOSFODNN7EXAMPLE",
        secret="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        region="us-east-1",
        seconds=86400,
        now=datetime(2013, 5, 24, tzinfo=UTC),
    )
    assert url.endswith(
        "X-Amz-Signature=aeeed9bbccd4d02ee5c0109b86d86835f995330da4c265957d157751f604d404"
    )


async def test_s3_calls() -> None:
    calls = []

    def answer(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path, request.content))
        return httpx.Response(200, content=b"data")

    storage = S3Storage(
        "https://s3.example.com/s3",
        "eu",
        "files",
        "id",
        "secret",
        link_seconds=900,
        transport=httpx.MockTransport(answer),
    )
    await storage.save("w1/a.pdf", b"data", "application/pdf")
    assert await storage.read("w1/a.pdf") == b"data"
    await storage.delete("w1/a.pdf")
    path = "/s3/files/w1/a.pdf"
    assert calls == [("PUT", path, b"data"), ("GET", path, b""), ("DELETE", path, b"")]
    assert "X-Amz-Expires=900" in storage.url("w1/a.pdf")


async def test_s3_error_doesnt_show_the_signed_link() -> None:
    storage = S3Storage(
        "https://s3.example.com",
        "eu",
        "files",
        "id",
        "secret",
        link_seconds=900,
        transport=httpx.MockTransport(lambda _: httpx.Response(403)),
    )
    with pytest.raises(RuntimeError) as error:
        await storage.read("w1/a.pdf")
    assert "Signature" not in str(error.value)
