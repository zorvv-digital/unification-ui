from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.channels.models import ChannelAccount


async def add_test_channels(session: AsyncSession, workspace_id: UUID) -> None:
    """Development: one connected account of each kind. Running it again adds nothing."""
    existing = set(
        await session.scalars(
            select(ChannelAccount.type).where(ChannelAccount.workspace_id == workspace_id)
        )
    )
    handles = {"whatsapp": "+971 50 000 0000", "instagram": "test.shop", "messenger": None}
    session.add_all(
        ChannelAccount(
            workspace_id=workspace_id,
            type=type,
            external_id=f"test-{type}-{workspace_id}",
            display_name="Test shop",
            handle=handle,
        )
        for type, handle in handles.items()
        if type not in existing
    )
    await session.commit()
