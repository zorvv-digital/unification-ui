"""A job that only proves that jobs work. Not registered in production."""

import logging

from app.jobs.app import job

log = logging.getLogger(__name__)


@job("example.echo", queue="fast")
async def echo(text: str) -> None:
    log.info("echo: %s", text)
