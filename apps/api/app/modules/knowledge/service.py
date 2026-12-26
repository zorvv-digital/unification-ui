"""What other features need from the knowledge of a business."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.prompt import KnownFile
from app.modules.knowledge.models import File, Instruction


async def known_to_the_ai(
    session: AsyncSession, workspace_id: UUID
) -> tuple[list[tuple[str, str]], list[KnownFile]]:
    """What is always in the prompt: names and descriptions of instructions, names of files."""
    instructions = await session.execute(
        select(Instruction.name, Instruction.description)
        .where(Instruction.workspace_id == workspace_id)
        .order_by(func.lower(Instruction.name))
    )
    files = await session.scalars(
        select(File).where(File.workspace_id == workspace_id).order_by(File.name, File.id)
    )
    return [(name, description) for name, description in instructions], [
        KnownFile(str(file.id), file.name, "PDF" if file.mime == "application/pdf" else "image")
        for file in files
    ]
