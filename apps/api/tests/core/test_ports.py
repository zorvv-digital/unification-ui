from abc import ABC

import pytest

from app.ports.agent_runtime import AgentRuntime
from app.ports.channel import Channel
from app.ports.llm import LLM
from app.ports.queue import Queue
from app.ports.realtime import Realtime
from app.ports.speech import SpeechToText
from app.ports.storage import Storage


@pytest.mark.parametrize(
    "port", [AgentRuntime, Channel, LLM, Queue, Realtime, SpeechToText, Storage]
)
def test_ports_are_documented_interfaces(port: type) -> None:
    assert issubclass(port, ABC)
    assert port.__doc__
