"""Opens the signed links of `LocalStorage`. Not part of the API contract; only in development."""

import mimetypes

from fastapi import APIRouter, Response

from app.adapters.registry import get_storage
from app.core.errors import not_found

router = APIRouter(prefix="/api/v1/local-files", include_in_schema=False)


@router.get("/{key:path}")
async def open_file(key: str, expires: int, signature: str) -> Response:
    storage = get_storage()
    if not storage.link_works(key, expires, signature):
        raise not_found()
    try:
        data = await storage.read(key)
    except FileNotFoundError:
        raise not_found() from None
    mime = mimetypes.guess_type(key)[0] or "application/octet-stream"
    return Response(data, media_type=mime, headers={"X-Content-Type-Options": "nosniff"})
