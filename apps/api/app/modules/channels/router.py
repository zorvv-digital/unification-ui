from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import RedirectResponse

from app.adapters.registry import get_connector
from app.core.db import Session
from app.core.schemas import ERRORS
from app.modules.channels import connect
from app.modules.channels.schemas import (
    Channel,
    ChannelList,
    ConnectConfig,
    InstagramStart,
    MessengerCode,
    MessengerConnect,
    MessengerPages,
    WhatsAppConnect,
)
from app.modules.identity.access import Access, Member, allowed_to

router = APIRouter(prefix="/api/v1/workspaces/{wid}/channels", tags=["channels"], responses=ERRORS)
callback_router = APIRouter(prefix="/api/v1/channels", include_in_schema=False)

Connector = Annotated[Access, Depends(allowed_to("channels.manage"))]


@router.get("")
async def list_channels(access: Member, session: Session) -> ChannelList:
    return await connect.list_channels(session, access)


@router.get("/meta/config")
async def get_config(_: Connector) -> ConnectConfig:
    return ConnectConfig(**get_connector().web_config())


@router.post("/whatsapp/connect", status_code=201)
async def connect_whatsapp(access: Connector, session: Session, body: WhatsAppConnect) -> Channel:
    """`409 channel_in_use`, `502 webhook_not_ready`: show the message."""
    return await connect.connect_whatsapp(session, access, body)


@router.get("/instagram/start")
async def start_instagram(access: Connector, session: Session) -> InstagramStart:
    return InstagramStart(url=await connect.start_instagram(session, access))


@router.post("/messenger/pages")
async def list_pages(access: Connector, session: Session, body: MessengerCode) -> MessengerPages:
    return await connect.list_pages(session, access, body.code)


@router.post("/messenger/connect", status_code=201)
async def connect_messenger(access: Connector, session: Session, body: MessengerConnect) -> Channel:
    return await connect.connect_messenger(session, access, body)


@router.delete("/{channel_id}", status_code=204)
async def disconnect(access: Connector, session: Session, channel_id: UUID) -> None:
    await connect.disconnect(session, access, channel_id)


@callback_router.get("/instagram/callback")
async def instagram_callback(
    session: Session, state: str = "", code: str | None = None, error: str | None = None
) -> RedirectResponse:
    """Instagram opens it in the person's browser, without our login: `state` says who it is."""
    page = await connect.finish_instagram(session, state, code, error)
    return RedirectResponse(page, status_code=302)
