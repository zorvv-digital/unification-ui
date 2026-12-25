"""Which adapter runs behind each port. Chosen by settings."""

from functools import lru_cache

from app.adapters.brevo.email import BrevoEmail
from app.adapters.local.auth import LocalAuth
from app.adapters.local.email import LogEmail
from app.adapters.supabase.auth import SupabaseAuth
from app.core.config import get_settings
from app.ports.auth import AuthProvider
from app.ports.email import EmailSender


@lru_cache
def get_auth_provider() -> AuthProvider:
    settings = get_settings()
    if settings.auth_provider == "supabase":
        return SupabaseAuth(settings.supabase_url)
    return LocalAuth()


@lru_cache
def get_email_sender() -> EmailSender:
    settings = get_settings()
    if settings.email_sender == "brevo":
        return BrevoEmail(settings.brevo_api_key.get_secret_value(), settings.email_from)
    return LogEmail()
