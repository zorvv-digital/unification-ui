from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession


class Queue(ABC):
    """Background and scheduled jobs."""

    @abstractmethod
    async def enqueue(
        self,
        session: AsyncSession,
        job: str,
        *,
        run_at: datetime | None = None,
        in_line: str | None = None,
        **args: Any,
    ) -> int:
        """Store job `job` with JSON arguments and return its id. `run_at` = not before this time.
        Jobs with the same `in_line` run one after the other, in the order they were stored.

        The job is part of the session's transaction. Why: a rolled-back change leaves no job
        behind, and a job never starts before the data it needs is saved.
        """
