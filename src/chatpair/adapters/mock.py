"""Deterministic in-process adapter used only for development and tests."""
from collections.abc import Callable
from dataclasses import dataclass
from chatpair.models.message import MessageEnvelope, MessageType

@dataclass(frozen=True, slots=True)
class MockReply:
    message_type: MessageType
    content: str

class MockAdapter:
    def __init__(self, handler: Callable[[MessageEnvelope], MockReply | None] | None = None):
        self._handler = handler or (lambda message: None)
        self.received: list[MessageEnvelope] = []

    def send_message(self, message: MessageEnvelope) -> MockReply | None:
        self.received.append(message)
        return self._handler(message)

