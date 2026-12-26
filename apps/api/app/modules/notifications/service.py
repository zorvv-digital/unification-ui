"""Alerts to people's devices. Until platform-ops builds them, they are only logged."""

import logging
from typing import Literal
from uuid import UUID

log = logging.getLogger(__name__)


async def notify(
    workspace_id: UUID, kind: Literal["channel_disconnected", "handover"], **data: str
) -> None:
    log.info("Alert %s for business %s: %s", kind, workspace_id, data)
