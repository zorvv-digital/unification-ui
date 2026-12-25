"""Column types that the tables share."""

from datetime import datetime
from typing import Annotated
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import mapped_column

Id = Annotated[UUID, mapped_column(primary_key=True, default=uuid4)]
Time = Annotated[datetime, mapped_column(DateTime(timezone=True))]
CreatedAt = Annotated[datetime, mapped_column(DateTime(timezone=True), server_default=func.now())]
WorkspaceId = Annotated[
    UUID, mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
]
