"""Which adapter runs behind each port. Chosen by settings."""

from functools import lru_cache

from app.adapters.agent_runtime.agno import AgnoRuntime
from app.adapters.agent_runtime.fake import FakeAgentRuntime
from app.adapters.brevo.email import BrevoEmail
from app.adapters.llm.fake import FakeLLM
from app.adapters.llm.openai_api import OpenAiLLM
from app.adapters.local.auth import LocalAuth
from app.adapters.local.email import LogEmail
from app.adapters.local.storage import LocalStorage
from app.adapters.meta.channel import MetaChannel
from app.adapters.meta.client import MetaClient
from app.adapters.meta.connector import MetaConnector
from app.adapters.meta.fake import FakeChannel
from app.adapters.meta.fake_connector import FakeConnector
from app.adapters.s3.storage import S3Storage
from app.adapters.speech.none import NoSpeech
from app.adapters.supabase.auth import SupabaseAuth
from app.core.config import get_settings
from app.modules.ai.llm_settings import find_model
from app.ports.agent_runtime import AgentRuntime
from app.ports.auth import AuthProvider
from app.ports.channel import Channel
from app.ports.connector import ChannelConnector
from app.ports.email import EmailSender
from app.ports.llm import LLM
from app.ports.speech import SpeechToText
from app.ports.storage import Storage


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


@lru_cache
def get_storage() -> Storage:
    settings = get_settings()
    if settings.storage == "s3":
        return S3Storage(
            endpoint=settings.s3_endpoint,
            region=settings.s3_region,
            bucket=settings.s3_bucket,
            key_id=settings.s3_access_key_id,
            secret=settings.s3_secret_access_key.get_secret_value(),
            link_seconds=settings.file_link_seconds,
        )
    return LocalStorage(
        settings.local_storage_folder,
        settings.api_url,
        settings.local_login_key,
        settings.file_link_seconds,
    )


@lru_cache
def get_meta_client() -> MetaClient:
    settings = get_settings()
    return MetaClient(
        settings.meta_graph_version,
        retries=settings.meta_retries,
        timeout=settings.meta_timeout_seconds,
    )


@lru_cache
def get_channel() -> Channel:
    settings = get_settings()
    if settings.channel_provider == "meta":
        return MetaChannel(get_meta_client(), {settings.meta_app_id, settings.instagram_app_id})
    return FakeChannel(get_storage())


@lru_cache
def get_connector() -> ChannelConnector:
    settings = get_settings()
    instagram_callback = f"{settings.api_url}/api/v1/channels/instagram/callback"
    if settings.channel_provider == "meta":
        return MetaConnector(
            get_meta_client(),
            app_id=settings.meta_app_id,
            app_secret=settings.meta_app_secret.get_secret_value(),
            wa_config_id=settings.meta_wa_config_id,
            fb_login_config_id=settings.meta_fb_login_config_id,
            instagram_app_id=settings.instagram_app_id,
            instagram_app_secret=settings.instagram_app_secret.get_secret_value(),
            instagram_callback=instagram_callback,
        )
    return FakeConnector(instagram_callback)


@lru_cache
def get_llm() -> LLM:
    settings = get_settings()
    if settings.ai_runtime == "agno":
        return OpenAiLLM(find_model, timeout=settings.ai_timeout_seconds)
    return FakeLLM()


@lru_cache
def get_agent_runtime() -> AgentRuntime:
    settings = get_settings()
    if settings.ai_runtime == "agno":
        return AgnoRuntime(
            get_llm(),
            timeout=settings.ai_timeout_seconds,
            max_tool_calls=settings.ai_max_tool_calls,
        )
    return FakeAgentRuntime()


@lru_cache
def get_speech_to_text() -> SpeechToText:
    return NoSpeech()
