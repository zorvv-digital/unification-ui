"""Files that people upload: PDF, JPG or PNG. The type comes from the content, not the name."""

import mimetypes
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import PurePath
from uuid import UUID, uuid4

from fastapi import UploadFile

from app.adapters.registry import get_storage
from app.core.errors import ApiError, validation_error

MB = 1024 * 1024
# WhatsApp rejects bigger images; small PDFs open fast on phones.
IMAGE_LIMIT = 5 * MB
PDF_LIMIT = 25 * MB
_FIRST_BYTES = {
    b"%PDF-": "application/pdf",
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
}


@dataclass(frozen=True)
class CheckedFile:
    data: bytes
    mime: str
    filename: str
    """As uploaded, with its ending."""

    @property
    def name(self) -> str:
        """Without the ending: "Price list 2026.pdf" is "Price list 2026"."""
        return PurePath(self.filename).stem


def _too_big(kind: str, size: int, limit: int) -> ApiError:
    # Rounded up, so a file just over the limit doesn't read as "5 MB".
    shown = f"{-(-size * 10 // MB) / 10:g}"
    return ApiError(
        413,
        "file_too_large",
        f"This {kind} is {shown} MB. {kind[0].upper()}{kind[1:]}s can be up to {limit // MB} MB.",
    )


async def check_upload(file: UploadFile, *, images_only: bool = False) -> CheckedFile:
    start = await file.read(8)
    mime = next((mime for first, mime in _FIRST_BYTES.items() if start.startswith(first)), None)
    if mime is None or (images_only and mime == "application/pdf"):
        kinds = "a JPG or PNG" if images_only else "a PDF, JPG or PNG"
        raise validation_error({"file": f"Upload {kinds}."})
    kind, limit = ("PDF", PDF_LIMIT) if mime == "application/pdf" else ("image", IMAGE_LIMIT)
    if file.size > limit:
        raise _too_big(kind, file.size, limit)
    await file.seek(0)
    return CheckedFile(await file.read(), mime, file.filename or "file")


@asynccontextmanager
async def stored(workspace_id: UUID, data: bytes, mime: str) -> AsyncIterator[str]:
    """Saves a file and gives its key; deletes it again when saving the row fails."""
    storage = get_storage()
    key = new_key(workspace_id, mime)
    await storage.save(key, data, mime)
    try:
        yield key
    except BaseException:
        await storage.delete(key)
        raise


def new_key(workspace_id: UUID, mime: str) -> str:
    """Where a file goes in the storage. Never the person's file name."""
    return f"{workspace_id}/{uuid4()}{mimetypes.guess_extension(mime.partition(';')[0]) or ''}"
