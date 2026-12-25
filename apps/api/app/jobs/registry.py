"""Importing a module registers its jobs. Every feature's `jobs.py` is listed here."""

import app.modules.identity.jobs  # noqa: F401
from app.core.config import get_settings

if get_settings().environment != "production":
    import app.jobs.example  # noqa: F401
