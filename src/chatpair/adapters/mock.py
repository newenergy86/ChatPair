"""Deterministic fault-injectable adapter used only by tests and development."""
from collections.abc import Callable
from enum import StrEnum
from time import sleep

from chatpair.models.message import MessageEnvelope
from chatpair.adapters.protocol import (
    AdapterDeliveryError,
    AdapterReply,
    AdapterResult,
    AdapterTimeoutError,
    DeliveryOutcome,
    DeliveryUnknownError,
)

MockReply = AdapterReply


class MockFault(StrEnum):
    NONE = "NONE"
    DELAY = "DELAY"
    TIMEOUT = "TIMEOUT"
    FAILURE = "FAILURE"
    PARTIAL_RESPONSE = "PARTIAL_RESPONSE"
    AMBIGUOUS = "AMBIGUOUS"


class MockAdapter:
    """A deterministic adapter; delay uses an injectable sleeper for fast tests."""

    def __init__(
        self,
        handler: Callable[[MessageEnvelope], AdapterReply | None] | None = None,
        *,
        fault: MockFault = MockFault.NONE,
        delay_seconds: float = 0,
        sleeper: Callable[[float], None] = sleep,
        reply: AdapterReply | None = None,
    ):
        if not isinstance(fault, MockFault):
            raise ValueError("fault must be a MockFault")
        if delay_seconds < 0:
            raise ValueError("delay_seconds must not be negative")
        self._handler = handler or (lambda message: reply)
        self._fault = fault
        self._delay_seconds = delay_seconds
        self._sleeper = sleeper
        self.received: list[MessageEnvelope] = []
        self.calls = 0

    def send_message(self, message: MessageEnvelope) -> AdapterResult:
        self.calls += 1
        if self._fault == MockFault.FAILURE:
            raise AdapterDeliveryError("mock definite failure before submission")
        if self._fault == MockFault.DELAY:
            self._sleeper(self._delay_seconds)
        self.received.append(message)
        if self._fault == MockFault.TIMEOUT:
            raise AdapterTimeoutError("mock timeout; submission outcome is unknown")
        if self._fault == MockFault.AMBIGUOUS:
            raise DeliveryUnknownError("mock submission outcome cannot be confirmed")
        reply = self._handler(message)
        if self._fault == MockFault.PARTIAL_RESPONSE:
            return AdapterResult(
                outcome=DeliveryOutcome.DELIVERED,
                reply=reply,
                response_complete=False,
            )
        return AdapterResult(outcome=DeliveryOutcome.DELIVERED, reply=reply)

