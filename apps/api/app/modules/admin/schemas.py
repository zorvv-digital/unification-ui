from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.schemas import Channel


class Usage(BaseModel):
    used: int
    limit: int


class AdminWorkspace(BaseModel):
    class Channels(BaseModel):
        connected: int
        disconnected: list[Channel]

    id: UUID
    name: str
    owner_email: str
    members: Usage
    ai_replies_this_month: int
    channels: Channels
    status: Literal["active", "blocked"]


class Limits(BaseModel):
    members: Usage
    products: Usage
    files: Usage
    instructions: Usage
    tags: Usage
    contact_fields: Usage


Limit = Annotated[int, Field(ge=0, le=1_000_000, strict=True)]


class LimitsChange(BaseModel):
    """Only the changed ones."""

    model_config = ConfigDict(extra="forbid")

    members: Limit | None = None
    products: Limit | None = None
    files: Limit | None = None
    instructions: Limit | None = None
    tags: Limit | None = None
    contact_fields: Limit | None = None
