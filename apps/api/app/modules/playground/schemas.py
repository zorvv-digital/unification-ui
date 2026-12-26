from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from app.core.schemas import Text


class AgentVersion(BaseModel):
    class Author(BaseModel):
        id: UUID
        name: str

    id: UUID
    number: int
    summary: str
    """What changed: "Replies are now shorter." """
    name: str | None
    """Given when it was saved."""
    saved: bool
    """The others are deleted after 30 days, except the current one."""
    current: bool
    """The live AI uses this one."""
    created_by: Author
    created_at: datetime


class SaveVersion(BaseModel):
    name: Text(100) | None = None


class NewPlaygroundMessage(BaseModel):
    text: Text(4096)


class PlaygroundMessage(BaseModel):
    class FileCard(BaseModel):
        """Nothing was sent."""

        name: str
        mime: str
        url: str
        """Works for 15 minutes."""

    class HandoverCard(BaseModel):
        """Here the AI would bring in the team."""

        reason: str
        reason_text: str
        """For people: "ready to buy"."""
        message: str

    class UsedVersion(BaseModel):
        id: UUID
        number: int

    id: UUID
    role: Literal["customer", "agent"]
    """`customer` = the person, who plays one."""
    texts: list[str]
    """One bubble each. The agent writes one or two."""
    files: list[FileCard]
    handover: HandoverCard | None
    version: UsedVersion | None
    """The version that answered; `null` when it was deleted meanwhile."""
    created_at: datetime
