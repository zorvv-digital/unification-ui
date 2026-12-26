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


class UsedVersion(BaseModel):
    id: UUID
    number: int


class AgentUpdate(BaseModel):
    """What the builder did after a report."""

    summary: str
    """For the person: "Replies are now shorter." When nothing changed: why."""
    changed_sections: list[str]
    """Empty = nothing changed."""
    version: UsedVersion | None
    """The new version. `null` when nothing changed, or when it was deleted meanwhile."""
    undo_version_id: UUID | None
    """For "Undo": revert to this one. `null` when nothing changed or there are newer changes."""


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

    id: UUID
    role: Literal["customer", "agent", "report", "builder"]
    """`customer` = the person, who plays one. `report` = what they didn't like, `builder` = what
    changed after it."""
    texts: list[str]
    """One bubble each. The agent writes one or two."""
    files: list[FileCard]
    handover: HandoverCard | None
    version: UsedVersion | None
    """The version that answered; `null` when it was deleted meanwhile."""
    update: AgentUpdate | None
    """Only for `builder`."""
    created_at: datetime


class NewReport(BaseModel):
    feedback: Text(2000)
    """What was wrong, and how it should be."""
