from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.core.db import Session
from app.core.schemas import ERRORS, Page
from app.modules.admin import service
from app.modules.admin.schemas import AdminWorkspace, Limits, LimitsChange
from app.modules.admin.service import PlatformAdmin

router = APIRouter(prefix="/api/v1/admin/workspaces", tags=["our admin panel"], responses=ERRORS)


@router.get("")
async def list_workspaces(
    session: Session,
    _: PlatformAdmin,
    q: Annotated[str | None, Query(description="Business name or owner email")] = None,
    cursor: str | None = None,
) -> Page[AdminWorkspace]:
    """Newest first, 50 per page."""
    return await service.list_workspaces(session, q, cursor)


@router.get("/{workspace_id}/limits")
async def get_limits(session: Session, _: PlatformAdmin, workspace_id: UUID) -> Limits:
    return await service.get_limits(session, workspace_id)


@router.put("/{workspace_id}/limits")
async def change_limits(
    session: Session, admin: PlatformAdmin, workspace_id: UUID, body: LimitsChange
) -> Limits:
    return await service.change_limits(session, admin, workspace_id, body)


@router.post("/{workspace_id}/block")
async def block(session: Session, admin: PlatformAdmin, workspace_id: UUID) -> AdminWorkspace:
    return await service.set_blocked(session, admin, workspace_id, True)


@router.post("/{workspace_id}/unblock")
async def unblock(session: Session, admin: PlatformAdmin, workspace_id: UUID) -> AdminWorkspace:
    return await service.set_blocked(session, admin, workspace_id, False)
