"""Settings -> AI controls of one business, loaded once and then asked per chat."""

from dataclasses import dataclass
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.ai.hours import TimeRange
from app.modules.ai.models import Agent, AiPlatformSwitch, AiSettings
from app.modules.ai.rule import Gates
from app.modules.identity.models import Workspace


def defaults(workspace_id: UUID) -> AiSettings:
    """Off for a new business: nobody's customers get an AI that wasn't tried."""
    config = get_settings()
    return AiSettings(
        workspace_id=workspace_id,
        enabled=False,
        delay_min_s=config.ai_delay_min_seconds,
        delay_max_s=config.ai_delay_max_seconds,
        human_first_s=config.ai_human_first_seconds,
        hours_enabled=False,
        hours=[],
        away_text=config.ai_away_text,
        away_says_ai=True,
        retry_per_minute=None,
    )


@dataclass(frozen=True)
class Controls:
    settings: AiSettings
    agent: Agent | None
    platforms_off: frozenset[str]
    blocked: bool
    zone: ZoneInfo

    @property
    def agent_ready(self) -> bool:
        return self.agent is not None and any(text.strip() for text in self.agent.sections.values())

    @property
    def hours(self) -> list[TimeRange]:
        """Empty = always active."""
        if not self.settings.hours_enabled:
            return []
        return [TimeRange.model_validate(one) for one in self.settings.hours]

    def gates(self, channel: str, *, connected: bool, chat_on: bool) -> Gates:
        return Gates(
            not_blocked=not self.blocked,
            connected=connected,
            agent_ready=self.agent_ready,
            account_on=self.settings.enabled,
            platform_on=channel not in self.platforms_off,
            chat_on=chat_on,
        )


async def load_controls(session: AsyncSession, workspace: Workspace) -> Controls:
    # Asked again on purpose: another request may have changed them since.
    newest = {"populate_existing": True}
    settings = await session.get(AiSettings, workspace.id, **newest)
    agent = await session.get(Agent, workspace.id, **newest)
    off = await session.scalars(
        select(AiPlatformSwitch.platform).where(
            AiPlatformSwitch.workspace_id == workspace.id, AiPlatformSwitch.enabled.is_(False)
        )
    )
    return Controls(
        settings=settings or defaults(workspace.id),
        agent=agent,
        platforms_off=frozenset(off),
        blocked=workspace.status == "blocked",
        zone=ZoneInfo(workspace.timezone),
    )
