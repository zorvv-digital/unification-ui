"""Importing a module registers its jobs. Every feature's `jobs.py` is listed here."""

from app.core.config import get_settings

if get_settings().environment != "production":
    import app.jobs.example  # noqa: F401
