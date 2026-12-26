"""Where Meta delivers. Checks that it is Meta, stores what came and answers; a job reads it."""

import hashlib
import hmac
import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Form, Query, Request, Response
from sqlalchemy.dialects.postgresql import insert

from app.adapters.meta.signature import BadSignature, is_signed, parse_signed_request
from app.core.config import Settings, get_settings
from app.core.db import Session
from app.core.errors import ApiError, not_found
from app.jobs.app import enqueue
from app.modules.channels.connection import access_removed
from app.modules.channels.models import WebhookEvent


def _settings() -> Settings:
    """Without the real Meta there is no secret to check anything with."""
    settings = get_settings()
    if settings.channel_provider != "meta":
        raise not_found()
    return settings


Meta = Annotated[Settings, Depends(_settings)]

# Not in the API's description: the web app never calls these.
router = APIRouter(prefix="/webhooks/meta", include_in_schema=False)


def _secrets(settings: Settings) -> list[str]:
    return [
        settings.meta_app_secret.get_secret_value(),
        settings.instagram_app_secret.get_secret_value(),
    ]


def _clean(value: Any) -> Any:
    """Postgres can't store the character 0, and one such message would block the delivery."""
    if isinstance(value, str):
        return value.replace("\x00", "")
    if isinstance(value, list):
        return [_clean(item) for item in value]
    if isinstance(value, dict):
        return {_clean(name): _clean(item) for name, item in value.items()}
    return value


@router.get("")
async def handshake(
    settings: Meta,
    mode: Annotated[str, Query(alias="hub.mode")] = "",
    token: Annotated[str, Query(alias="hub.verify_token")] = "",
    challenge: Annotated[str, Query(alias="hub.challenge")] = "",
) -> Response:
    """Meta asks once, when someone enters our address in its dashboard."""
    ours = settings.meta_webhook_verify_token.get_secret_value()
    if mode != "subscribe" or not hmac.compare_digest(token.encode(), ours.encode()):
        raise ApiError(403, "forbidden", "Wrong token.")
    return Response(challenge, media_type="text/plain")


@router.post("")
async def deliver(settings: Meta, request: Request, session: Session) -> Response:
    body = await request.body()
    if not is_signed(body, request.headers.get("x-hub-signature-256"), _secrets(settings)):
        raise ApiError(401, "bad_signature", "Wrong signature.")
    payload = _clean(json.loads(body))
    event_id = await session.scalar(
        insert(WebhookEvent)
        .values(
            object=str(payload.get("object", "")),
            body_sha256=hashlib.sha256(body).hexdigest(),
            payload=payload,
        )
        .on_conflict_do_nothing(index_elements=[WebhookEvent.body_sha256])
        .returning(WebhookEvent.id)
    )
    if event_id:  # else Meta sent the same again
        await enqueue(session, "inbox.process_event", event_id=str(event_id))
    await session.commit()
    return Response()


@router.post("/deauthorize")
async def deauthorize(
    settings: Meta, session: Session, signed_request: Annotated[str, Form()]
) -> Response:
    """Someone removed our app in their Instagram or Facebook settings."""
    try:
        data = parse_signed_request(signed_request, _secrets(settings))
    except BadSignature:
        raise ApiError(401, "bad_signature", "Wrong signature.") from None
    await access_removed(session, str(data.get("user_id", "")))
    return Response()
