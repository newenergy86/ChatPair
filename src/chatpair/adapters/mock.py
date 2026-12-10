"""Deterministic fault-injectable adapter used only by tests and development."""
from collections.abc import Callable
from enum import StrEnum
from time import sleep

from chatpair.models.message import MessageEnvelope
from chatpair.adapters.protocol import (
    AdapterConnectionError,
    AdapterConnectionState,
    AdapterDeliveryError,
    AdapterHealth,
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
    """A deterministic adapter with a controllable in-memory lifecycle."""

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
        # Preserve the v1 mock's ready-to-dispatch behavior.
        self._connection_state = AdapterConnectionState.CONNECTED
        self.received: list[MessageEnvelope] = []
        self.calls = 0
        self._idempotency_results: dict[str, tuple[str, AdapterResult]] = {}
        self._idempotency_errors: dict[str, tuple[str, Exception]] = {}

    @property
    def connection_state(self) -> AdapterConnectionState:
        return self._connection_state

    def connect(self) -> None:
        """Establish the simulated connection; safe to call repeatedly."""
        self._connection_state = AdapterConnectionState.CONNECTED

    def disconnect(self) -> None:
        """Close the simulated connection; safe to call repeatedly."""
        self._connection_state = AdapterConnectionState.DISCONNECTED

    def health_check(self) -> AdapterHealth:
        """Return a typed snapshot without changing connection state."""
        return AdapterHealth(state=self._connection_state)

    def send_message(self, message: MessageEnvelope, idempotency_key: str) -> AdapterResult:
        if self._connection_state != AdapterConnectionState.CONNECTED:
            raise AdapterDeliveryError("mock adapter is disconnected; message was not submitted")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key must be a non-empty string")
        previous_error = self._idempotency_errors.get(idempotency_key)
        if previous_error is not None:
            previous_message_id, previous_exception = previous_error
            if previous_message_id != message.message_id:
                raise ValueError("idempotency_key was already used for a different message")
            raise previous_exception
        previous = self._idempotency_results.get(idempotency_key)
        if previous is not None:
            previous_message_id, previous_result = previous
            if previous_message_id != message.message_id:
                raise ValueError("idempotency_key was already used for a different message")
            return previous_result
        self.calls += 1
        if self._fault == MockFault.FAILURE:
            raise AdapterDeliveryError("mock definite failure before submission")
        if self._fault == MockFault.DELAY:
            self._sleeper(self._delay_seconds)
        self.received.append(message)
        if self._fault == MockFault.TIMEOUT:
            error = AdapterTimeoutError("mock timeout; submission outcome is unknown")
            self._idempotency_errors[idempotency_key] = (message.message_id, error)
            raise error
        if self._fault == MockFault.AMBIGUOUS:
            error = DeliveryUnknownError("mock submission outcome cannot be confirmed")
            self._idempotency_errors[idempotency_key] = (message.message_id, error)
            raise error
        reply = self._handler(message)
        if self._fault == MockFault.PARTIAL_RESPONSE:
            result = AdapterResult(
                outcome=DeliveryOutcome.DELIVERED,
                reply=reply,
                response_complete=False,
            )
            self._idempotency_results[idempotency_key] = (message.message_id, result)
            return result
        result = AdapterResult(outcome=DeliveryOutcome.DELIVERED, reply=reply)
        self._idempotency_results[idempotency_key] = (message.message_id, result)
        return result
