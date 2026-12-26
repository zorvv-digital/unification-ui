"""Importing a module registers its jobs. Every feature's `jobs.py` is listed here."""

import app.modules.channels.jobs
import app.modules.contacts.fields
import app.modules.identity.jobs
import app.modules.inbox.jobs
import app.modules.knowledge.product_import  # noqa: F401
from app.core.config import get_settings

if get_settings().environment != "production":
    import app.jobs.example  # noqa: F401
