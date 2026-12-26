from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, StringConstraints

from app.core.schemas import Text

TagColor = Literal["red", "orange", "yellow", "green", "teal", "blue", "purple", "pink"]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class ManagedTag(BaseModel):
    id: UUID
    name: str
    description: str
    """In plain words, who gets this tag. The AI reads it."""
    color: TagColor
    contact_count: int


class Tags(BaseModel):
    items: list[ManagedTag]
    used: int
    limit: int
    auto_tagging: bool
    """The switch "AI adds tags automatically"."""


class NewTag(BaseModel):
    name: Text(40)
    description: Description = ""
    color: TagColor


class TagChange(BaseModel):
    """Only what changes."""

    name: Text(40) | None = None
    description: Description | None = None
    color: TagColor | None = None


class AddedTag(BaseModel):
    tag_id: UUID


class TaggingSettings(BaseModel):
    auto_tagging: bool
