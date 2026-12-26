import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.jobs.registry  # noqa: F401
from app.adapters.local.files_router import router as local_files_router
from app.adapters.meta.webhooks import router as meta_webhooks_router
from app.core.config import get_settings
from app.core.db import get_engine
from app.core.errors import add_error_handlers
from app.core.logging import setup_logging
from app.jobs.app import run_workers, stop
from app.modules.admin.router import router as admin_router
from app.modules.ai.router import router as ai_router
from app.modules.channels.router import callback_router as instagram_callback_router
from app.modules.channels.router import router as channels_router
from app.modules.contacts.router import router as contacts_router
from app.modules.health.router import router as health_router
from app.modules.identity.router import router as identity_router
from app.modules.inbox.router import router as inbox_router
from app.modules.knowledge.router import router as knowledge_router
from app.modules.local_login.router import router as local_login_router
from app.modules.playground.router import router as playground_router
from app.modules.tagging.router import router as tagging_router
from app.realtime.router import router as realtime_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    setup_logging()
    workers = asyncio.create_task(run_workers())
    yield
    await stop(workers)
    await get_engine().dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Unified Platform API",
        lifespan=lifespan,
        openapi_url=None if settings.environment == "production" else "/openapi.json",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.web_url],
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type"],
    )
    add_error_handlers(app)
    for router in (
        health_router,
        realtime_router,
        identity_router,
        inbox_router,
        ai_router,
        playground_router,
        contacts_router,
        tagging_router,
        knowledge_router,
        admin_router,
        channels_router,
        instagram_callback_router,
        meta_webhooks_router,
    ):
        app.include_router(router)
    if settings.auth_provider == "local":
        app.include_router(local_login_router)
    if settings.storage == "local":
        app.include_router(local_files_router)
    return app


app = create_app()
