import logging

from fastapi import APIRouter, Response
from sqlalchemy import text

from app.core.db import Session
from app.modules.health.schemas import Health

log = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


@router.get("/health", responses={503: {"model": Health}})
async def health(session: Session, response: Response) -> Health:
    try:
        await session.execute(text("SELECT 1"))
    except Exception as exc:
        # Only the type: the message holds the host and the user.
        log.warning("Health check: database unreachable (%s)", type(exc).__name__)
        response.status_code = 503
        return Health(status="degraded", database="unreachable")
    return Health(status="ok", database="ok")
