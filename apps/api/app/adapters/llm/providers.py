"""The providers of decision 0003. All of them speak OpenAI's language."""

import base64
from typing import Any

import httpx
from pydantic import BaseModel

from app.ports.llm import Image, LlmError

ADDRESSES: dict[str, str | None] = {
    "openai": None,  # the library knows it
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "deepinfra": "https://api.deepinfra.com/v1/openai",
}

# Providers refuse a strict schema with these. We check them ourselves afterwards.
_NOT_STRICT = {"minLength", "maxLength", "default", "title"}


def strict_schema(model: type[BaseModel]) -> dict[str, Any]:
    """The JSON schema that a provider can enforce: no other fields, and none left out."""

    def clean(part: Any, *, names: bool = False) -> Any:
        if isinstance(part, list):
            return [clean(item) for item in part]
        if not isinstance(part, dict):
            return part
        if names:  # here the keys are the names of our fields
            return {name: clean(value) for name, value in part.items()}
        cleaned = {
            key: clean(value, names=key in ("properties", "$defs"))
            for key, value in part.items()
            if key not in _NOT_STRICT
        }
        if cleaned.get("type") == "object":
            cleaned["additionalProperties"] = False
            cleaned["required"] = list(cleaned.setdefault("properties", {}))
        return cleaned

    return clean(model.model_json_schema())


def as_data_url(image: Image) -> str:
    return f"data:{image.mime};base64,{base64.b64encode(image.data).decode()}"


def http_client(timeout: float) -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=timeout)


def failed(provider: str, error: BaseException) -> LlmError:
    """Only the kind of error: providers quote the request, and that holds a customer's words."""
    status = getattr(error, "status_code", None)
    return LlmError(f"{provider}: {type(error).__name__}{f' {status}' if status else ''}")
