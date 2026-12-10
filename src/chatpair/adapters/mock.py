"""Deterministic fault-injectable adapter used only by tests and development."""
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from time import sleep

from chatpair.models.message import MessageEnvelope
from chatpair.adapters.protocol import (
    AdapterConnectionState,
    AdapterDeliveryError,
    AdapterHealth,
    AdapterReply,
    AdapterResponse,
    AdapterResponseState,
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
    PENDING_RESPONSE = "PENDING_RESPONSE"


@dataclass(slots=True)
class _MockResponseRecord:
    message_id: str
    reply: AdapterReply | None
    polls_remaining: int
    state: AdapterResponseState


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
        pending_polls: int = 1,
    ):
        if not isinstance(fault, MockFault):
            raise ValueError("fault must be a MockFault")
        if delay_seconds < 0:
            raise ValueError("delay_seconds must not be negative")
        if not isinstance(pending_polls, int) or isinstance(pending_polls, bool) or pending_polls < 0:
            raise ValueError("pending_polls must be a non-negative integer")
        self._handler = handler or (lambda message: reply)
        self._fault = fault
        self._delay_seconds = delay_seconds
        self._sleeper = sleeper
        self._pending_polls = pending_polls
        # Preserve the v1 mock's ready-to-dispatch behavior.
        self._connection_state = AdapterConnectionState.CONNECTED
        self.received: list[MessageEnvelope] = []
        self.calls = 0
        self._idempotency_results: dict[str, tuple[str, AdapterResult]] = {}
        self._idempotency_errors: dict[str, tuple[str, Exception]] = {}
        self._responses: dict[str, _MockResponseRecord] = {}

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
            self._responses[idempotency_key] = _MockResponseRecord(
                message_id=message.message_id,
                reply=None,
                polls_remaining=0,
                state=AdapterResponseState.PENDING,
            )
        elif self._fault == MockFault.PENDING_RESPONSE:
            result = AdapterResult(
                outcome=DeliveryOutcome.DELIVERED,
                response_complete=False,
            )
            self._responses[idempotency_key] = _MockResponseRecord(
                message_id=message.message_id,
                reply=reply,
                polls_remaining=self._pending_polls,
                state=AdapterResponseState.PENDING,
            )
        else:
            result = AdapterResult(outcome=DeliveryOutcome.DELIVERED, reply=reply)
            self._responses[idempotency_key] = _MockResponseRecord(
                message_id=message.message_id,
                reply=reply,
                polls_remaining=0,
                state=AdapterResponseState.COMPLETE,
            )
        self._idempotency_results[idempotency_key] = (message.message_id, result)
        return result

    def get_response(self, message: MessageEnvelope, idempotency_key: str) -> AdapterResponse:
        """Return one immediate response snapshot; never sleeps or resubmits."""
        record = self._responses.get(idempotency_key)
        if record is None or record.message_id != message.message_id:
            raise ValueError("no response record exists for this message and idempotency key")
        if record.state == AdapterResponseState.PENDING and record.polls_remaining > 0:
            record.polls_remaining -= 1
            return AdapterResponse(state=AdapterResponseState.PENDING)
        if record.state == AdapterResponseState.PENDING and self._fault == MockFault.PARTIAL_RESPONSE:
            return AdapterResponse(state=AdapterResponseState.PENDING)
        if record.state == AdapterResponseState.PENDING:
            record.state = AdapterResponseState.COMPLETE
        return AdapterResponse(state=record.state, reply=record.reply)
