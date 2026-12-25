from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.core.schemas import ERRORS, Page
from app.modules.admin import examples
from app.modules.admin.schemas import AdminWorkspace, Limits, LimitsChange, Usage

router = APIRouter(prefix="/api/v1/admin/workspaces", tags=["our admin panel"], responses=ERRORS)


def _example(workspace_id: UUID) -> AdminWorkspace:
    items = examples.WORKSPACES
    return next((w for w in items if w.id == workspace_id), items[0])


@router.get("")
async def list_workspaces(
    q: Annotated[str | None, Query(description="Business name or owner email")] = None,
    cursor: str | None = None,
) -> Page[AdminWorkspace]:
    items = examples.WORKSPACES
    return Page(
        items=[w for w in items if (q or "").lower() in f"{w.name} {w.owner_email}".lower()],
        next_cursor=None,
    )


@router.get("/{workspace_id}/limits")
async def get_limits(workspace_id: UUID) -> Limits:
    return examples.LIMITS


@router.put("/{workspace_id}/limits")
async def change_limits(workspace_id: UUID, body: LimitsChange) -> Limits:
    changed = {
        key: Usage(used=getattr(examples.LIMITS, key).used, limit=value)
        for key, value in body.model_dump(exclude_none=True).items()
    }
    return examples.LIMITS.model_copy(update=changed)


@router.post("/{workspace_id}/block")
async def block(workspace_id: UUID) -> AdminWorkspace:
    return _example(workspace_id).model_copy(update={"status": "blocked"})


@router.post("/{workspace_id}/unblock")
async def unblock(workspace_id: UUID) -> AdminWorkspace:
    return _example(workspace_id).model_copy(update={"status": "active"})
