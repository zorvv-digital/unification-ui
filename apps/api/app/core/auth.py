"""Who is calling. Placeholder: identity-and-access replaces it with the real login."""

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends

from app.core.errors import not_authenticated


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    workspace_ids: frozenset[UUID] = frozenset()


async def get_current_user() -> CurrentUser:
    raise not_authenticated()


User = Annotated[CurrentUser, Depends(get_current_user)]
