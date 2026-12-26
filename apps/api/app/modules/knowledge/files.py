from uuid import UUID

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.core.errors import not_found
from app.core.files import check_upload, stored
from app.core.schemas import Page
from app.modules.identity.access import Access
from app.modules.knowledge.models import File
from app.modules.knowledge.schemas import File as FileOut
from app.modules.plans.service import register_counter, require_limit


async def _count(session: AsyncSession, workspace_id: UUID) -> int:
    return await session.scalar(select(func.count()).where(File.workspace_id == workspace_id))


register_counter("files", _count)


def _out(file: File) -> FileOut:
    return FileOut(
        id=file.id,
        name=file.name,
        mime=file.mime,
        size_bytes=file.size_bytes,
        url=get_storage().url(file.storage_key),
        created_at=file.created_at,
    )


async def find_file(session: AsyncSession, workspace_id: UUID, file_id: UUID) -> File | None:
    return await session.scalar(
        select(File).where(File.id == file_id, File.workspace_id == workspace_id)
    )


async def _find(session: AsyncSession, workspace_id: UUID, file_id: UUID) -> File:
    file = await find_file(session, workspace_id, file_id)
    if file is None:
        raise not_found()
    return file


async def list_files(session: AsyncSession, workspace_id: UUID) -> Page[FileOut]:
    files = await session.scalars(
        select(File).where(File.workspace_id == workspace_id).order_by(File.name, File.id)
    )
    return Page(items=[_out(file) for file in files], next_cursor=None)


async def upload_file(session: AsyncSession, access: Access, upload: UploadFile) -> FileOut:
    checked = await check_upload(upload)
    workspace_id = access.workspace.id
    async with stored(workspace_id, checked.data, checked.mime) as key:
        await require_limit(session, workspace_id, "files")
        file = File(
            workspace_id=workspace_id,
            name=checked.name[:120],
            storage_key=key,
            mime=checked.mime,
            size_bytes=len(checked.data),
            uploaded_by=access.user.id,
        )
        session.add(file)
        await session.commit()
    return _out(file)


async def rename_file(
    session: AsyncSession, workspace_id: UUID, file_id: UUID, name: str
) -> FileOut:
    file = await _find(session, workspace_id, file_id)
    file.name = name
    await session.commit()
    return _out(file)


async def delete_file(session: AsyncSession, workspace_id: UUID, file_id: UUID) -> None:
    file = await _find(session, workspace_id, file_id)
    await session.delete(file)
    await session.commit()
    await get_storage().delete(file.storage_key)
