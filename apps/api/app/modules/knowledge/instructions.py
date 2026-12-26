from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import not_found, validation_error
from app.core.schemas import Page, changes
from app.modules.knowledge.models import Instruction
from app.modules.knowledge.schemas import Instruction as InstructionOut
from app.modules.knowledge.schemas import InstructionChange, NewInstruction
from app.modules.plans.service import register_counter, require_limit


async def _count(session: AsyncSession, workspace_id: UUID) -> int:
    return await session.scalar(
        select(func.count()).where(Instruction.workspace_id == workspace_id)
    )


register_counter("instructions", _count)


async def _find(session: AsyncSession, workspace_id: UUID, instruction_id: UUID) -> Instruction:
    instruction = await session.scalar(
        select(Instruction).where(
            Instruction.id == instruction_id, Instruction.workspace_id == workspace_id
        )
    )
    if instruction is None:
        raise not_found()
    return instruction


async def find_instruction(
    session: AsyncSession, workspace_id: UUID, name: str
) -> Instruction | None:
    """By its name, in any letter case, like the rule that a name exists once."""
    return await session.scalar(
        select(Instruction).where(
            Instruction.workspace_id == workspace_id,
            func.lower(Instruction.name) == func.lower(name.strip()),
        )
    )


async def _save(session: AsyncSession, instruction: Instruction) -> InstructionOut:
    session.add(instruction)
    try:
        await session.commit()
    except IntegrityError as error:
        if "uq_instructions_name" not in str(error):
            raise
        raise validation_error(
            {"name": "You already have an instruction with this name."}
        ) from None
    await session.refresh(instruction)
    return InstructionOut.model_validate(instruction, from_attributes=True)


async def list_instructions(session: AsyncSession, workspace_id: UUID) -> Page[InstructionOut]:
    rows = await session.scalars(
        select(Instruction)
        .where(Instruction.workspace_id == workspace_id)
        .order_by(func.lower(Instruction.name))
    )
    items = [InstructionOut.model_validate(row, from_attributes=True) for row in rows]
    return Page(items=items, next_cursor=None)


async def add_instruction(
    session: AsyncSession, workspace_id: UUID, new: NewInstruction
) -> InstructionOut:
    await require_limit(session, workspace_id, "instructions")
    return await _save(session, Instruction(workspace_id=workspace_id, **new.model_dump()))


async def change_instruction(
    session: AsyncSession, workspace_id: UUID, instruction_id: UUID, change: InstructionChange
) -> InstructionOut:
    instruction = await _find(session, workspace_id, instruction_id)
    for name, value in changes(change, "name", "description", "body").items():
        setattr(instruction, name, value)
    return await _save(session, instruction)


async def delete_instruction(
    session: AsyncSession, workspace_id: UUID, instruction_id: UUID
) -> None:
    await session.delete(await _find(session, workspace_id, instruction_id))
    await session.commit()
