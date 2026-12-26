"""Importing a module registers its jobs, or what the AI may use. All of them are listed here."""

import app.modules.ai.handover
import app.modules.ai.jobs
import app.modules.channels.jobs
import app.modules.contacts.fields
import app.modules.identity.jobs
import app.modules.inbox.jobs
import app.modules.knowledge.product_import
import app.modules.knowledge.tools
import app.modules.playground.versions
import app.modules.tagging.classifier  # noqa: F401
from app.core.config import get_settings

if get_settings().environment != "production":
    import app.jobs.example  # noqa: F401
