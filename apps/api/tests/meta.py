"""A pretend Meta for tests: answers HTTP calls, and never lets one out to the internet."""

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.adapters.meta.client import MetaClient

Answer = dict[str, Any] | httpx.Response | Exception | Callable[[httpx.Request], Any]


def refusal(code: int, subcode: int | None = None, status: int = 400) -> httpx.Response:
    error = {"message": "No", "code": code, "error_subcode": subcode}
    return httpx.Response(status, json={"error": error})


@dataclass
class PretendMeta:
    """`meta.answers["POST /v27.0/1/messages"] = {...}`; a list gives one answer per call."""

    answers: dict[str, Answer | list[Answer]] = field(default_factory=dict)
    calls: list[httpx.Request] = field(default_factory=list)

    def _answer(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        key = f"{request.method} {request.url.path}"
        assert key in self.answers, f"Unexpected call: {key}"
        answer = self.answers[key]
        if isinstance(answer, list):
            answer = answer.pop(0)
        if isinstance(answer, Exception):
            raise answer
        if callable(answer):
            answer = answer(request)
        return answer if isinstance(answer, httpx.Response) else httpx.Response(200, json=answer)

    @property
    def client(self) -> MetaClient:
        return MetaClient(
            "v27.0", retries=2, timeout=1, transport=httpx.MockTransport(self._answer)
        )

    @property
    def paths(self) -> list[str]:
        return [f"{call.method} {call.url.path}" for call in self.calls]

    def body(self, number: int = -1) -> dict[str, Any]:
        return json.loads(self.calls[number].content)
