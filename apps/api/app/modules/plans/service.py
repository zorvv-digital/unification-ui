"""How much a business may add, and what it used. The code knows limits, never plan names."""

from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime
from typing import Literal, get_args
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError
from app.modules.identity.models import Workspace
from app.modules.plans.models import Plan, UsageEvent, WorkspaceLimit

LimitKey = Literal["members", "products", "files", "instructions", "tags", "contact_fields"]
LIMIT_KEYS: list[LimitKey] = list(get_args(LimitKey))
UsageKind = Literal["ai_reply", "reply_draft", "playground", "classifier"]
Counter = Callable[[AsyncSession, UUID], Awaitable[int]]

# {one}: "team member", "team members"
_MESSAGES: dict[LimitKey, tuple[str, str, str]] = {
    "members": ("team member", "team members", "Remove a member, or contact us to add more."),
    "products": ("product", "products", "Delete some, or contact us to add more."),
    "files": ("file", "files", "Delete some, or contact us to add more."),
    "instructions": ("instruction", "instructions", "Delete one, or contact us to add more."),
    "tags": ("tag", "tags", "Delete one to add another."),
    "contact_fields": ("field", "fields", "Delete one to add another."),
}
_counters: dict[str, Counter] = {}


def register_counter(key: LimitKey, count: Counter) -> None:
    """The module that owns the things says how many a business has now."""
    if key in _counters:
        raise ValueError(f"'{key}' already has a counter")
    _counters[key] = count


async def get_limits(session: AsyncSession, workspace_id: UUID) -> dict[str, int]:
    plan = await session.scalar(
        select(Plan.limits)
        .join(Workspace, Workspace.plan_id == Plan.id)
        .where(Workspace.id == workspace_id)
    )
    own = await session.execute(
        select(WorkspaceLimit.key, WorkspaceLimit.value).where(
            WorkspaceLimit.workspace_id == workspace_id
        )
    )
    return {**plan, **{key: value for key, value in own}}


async def get_limit(session: AsyncSession, workspace_id: UUID, key: LimitKey) -> int:
    return (await get_limits(session, workspace_id))[key]


async def get_usage(session: AsyncSession, workspace_id: UUID, key: LimitKey) -> tuple[int, int]:
    """(used, limit). Things that no module counts yet: 0 used."""
    limit = await get_limit(session, workspace_id, key)
    count = _counters.get(key)
    return (await count(session, workspace_id) if count else 0), limit


async def require_limit(
    session: AsyncSession, workspace_id: UUID, key: LimitKey, adding: int = 1
) -> None:
    """Call it before adding, in the same transaction.

    T2: it locks the business's row until the commit. Why: two people adding at once can't pass
    the limit.
    """
    await session.execute(
        select(Workspace.id).where(Workspace.id == workspace_id).with_for_update(key_share=True)
    )
    limit = await get_limit(session, workspace_id, key)
    used = await _counters[key](session, workspace_id)
    if used + adding > limit:
        one, many, advice = _MESSAGES[key]
        raise ApiError(
            403,
            "limit_reached",
            f"You've reached {limit:,} {one if limit == 1 else many}. {advice}",
            limit=limit,
            used=used,
        )


async def set_limits(
    session: AsyncSession, workspace_id: UUID, limits: Mapping[str, int], set_by: UUID | None
) -> None:
    for key, value in limits.items():
        new = {"value": value, "set_by": set_by, "updated_at": func.now()}
        await session.execute(
            insert(WorkspaceLimit)
            .values(workspace_id=workspace_id, key=key, **new)
            .on_conflict_do_update(index_elements=["workspace_id", "key"], set_=new)
        )


async def record_usage(
    session: AsyncSession,
    workspace_id: UUID,
    kind: UsageKind,
    model: str,
    tokens_in: int,
    tokens_out: int,
    ref_id: UUID | None,
    idempotency_key: str,
) -> None:
    """T1: the same key counts once. Why: a retried job must not count twice."""
    await session.execute(
        insert(UsageEvent)
        .values(
            workspace_id=workspace_id,
            kind=kind,
            model=model,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            ref_id=ref_id,
            idempotency_key=idempotency_key,
        )
        .on_conflict_do_nothing(index_elements=["idempotency_key"])
    )


async def count_usage(
    session: AsyncSession, workspace_id: UUID, kind: UsageKind, start: datetime, end: datetime
) -> int:
    """`start` included, `end` not."""
    return await session.scalar(
        select(func.count())
        .select_from(UsageEvent)
        .where(
            UsageEvent.workspace_id == workspace_id,
            UsageEvent.kind == kind,
            UsageEvent.created_at >= start,
            UsageEvent.created_at < end,
        )
    )
