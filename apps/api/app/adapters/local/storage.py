import asyncio
import hashlib
import hmac
import time
from pathlib import Path
from urllib.parse import quote, urlencode

from app.ports.storage import Storage


class LocalStorage(Storage):
    """Files in a folder. The API itself serves the signed links (`local_files.py`)."""

    def __init__(self, folder: str, api_url: str, key: str, link_seconds: int):
        self.folder = Path(folder).resolve()
        self.api_url = api_url
        self.key = key.encode()
        self.link_seconds = link_seconds

    def _path(self, key: str) -> Path:
        path = (self.folder / key).resolve()
        if not path.is_relative_to(self.folder):
            raise ValueError("The key leaves the folder")
        return path

    async def save(self, key: str, data: bytes, mime: str) -> None:
        def write() -> None:
            path = self._path(key)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

        await asyncio.to_thread(write)

    async def read(self, key: str) -> bytes:
        return await asyncio.to_thread(self._path(key).read_bytes)

    async def delete(self, key: str) -> None:
        await asyncio.to_thread(self._path(key).unlink, missing_ok=True)

    def url(self, key: str) -> str:
        expires = int(time.time()) + self.link_seconds
        query = urlencode({"expires": expires, "signature": self._sign(key, expires)})
        return f"{self.api_url}/api/v1/local-files/{quote(key)}?{query}"

    def _sign(self, key: str, expires: int) -> str:
        return hmac.new(self.key, f"{key}:{expires}".encode(), hashlib.sha256).hexdigest()

    def link_works(self, key: str, expires: int, signature: str) -> bool:
        return expires > time.time() and hmac.compare_digest(self._sign(key, expires), signature)
