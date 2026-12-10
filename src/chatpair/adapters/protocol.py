"""Provider-neutral adapter contracts for message transport and response observation."""
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol, runtime_checkable

from chatpair.models.message import MessageType

if TYPE_CHECKING:
    from chatpair.models.message import MessageEnvelope


class DeliveryOutcome(StrEnum):
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    DELIVERY_UNKNOWN = "DELIVERY_UNKNOWN"


class AdapterConnectionState(StrEnum):
    CONNECTED = "CONNECTED"
    DISCONNECTED = "DISCONNECTED"


class AdapterResponseState(StrEnum):
    PENDING = "PENDING"
    COMPLETE = "COMPLETE"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True, slots=True)
class AdapterHealth:
    state: AdapterConnectionState
    detail: str | None = None

    @property
    def is_healthy(self) -> bool:
        return self.state == AdapterConnectionState.CONNECTED


@dataclass(frozen=True, slots=True)
class AdapterReply:
    message_type: MessageType
    content: str

    def __post_init__(self) -> None:
        if not isinstance(self.message_type, MessageType):
            raise ValueError("message_type must be a MessageType")
        if not isinstance(self.content, str) or not self.content.strip():
            raise ValueError("reply content must be non-empty")


@dataclass(frozen=True, slots=True)
class AdapterResult:
    outcome: DeliveryOutcome
    reply: AdapterReply | None = None
    response_complete: bool = True
    error: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.outcome, DeliveryOutcome):
            raise ValueError("outcome must be a DeliveryOutcome")
        if self.outcome == DeliveryOutcome.DELIVERED and self.error:
            raise ValueError("delivered result cannot contain an error")
        if self.outcome != DeliveryOutcome.DELIVERED and self.reply is not None:
            raise ValueError("failed or unknown delivery cannot contain a reply")
        if self.outcome != DeliveryOutcome.DELIVERED and not self.error:
            raise ValueError("failed or unknown delivery must include an error")
        if not isinstance(self.response_complete, bool):
            raise ValueError("response_complete must be boolean")


@dataclass(frozen=True, slots=True)
class AdapterResponse:
    """One non-blocking snapshot of the response to a previously submitted message."""

    state: AdapterResponseState
    reply: AdapterReply | None = None
    error: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.state, AdapterResponseState):
            raise ValueError("state must be an AdapterResponseState")
        if self.state == AdapterResponseState.COMPLETE and self.error:
            raise ValueError("complete response cannot contain an error")
        if self.state != AdapterResponseState.COMPLETE and self.reply is not None:
            raise ValueError("only a complete response may contain a reply")
        if self.state in {AdapterResponseState.FAILED, AdapterResponseState.UNKNOWN} and not self.error:
            raise ValueError("failed or unknown response must include an error")
        if self.state == AdapterResponseState.PENDING and self.error:
            raise ValueError("pending response cannot contain an error")


class AdapterDeliveryError(Exception):
    """The adapter can prove that submission did not take place."""


class DeliveryUnknownError(Exception):
    """Submission may have taken place, but the adapter cannot confirm it."""


class AdapterTimeoutError(DeliveryUnknownError):
    """The adapter timed out after submission may have started."""


class AdapterConnectionError(AdapterDeliveryError):
    """The adapter could not establish or maintain its transport connection."""


@runtime_checkable
class MessageAdapter(Protocol):
    """Minimal message-submission contract consumed by MessageRouter."""

    def send_message(self, message: "MessageEnvelope", idempotency_key: str) -> AdapterResult: ...


@runtime_checkable
class AdapterLifecycle(Protocol):
    """Optional lifecycle contract, separate from message dispatch."""

    def connect(self) -> None: ...

    def disconnect(self) -> None: ...

    def health_check(self) -> AdapterHealth: ...


@runtime_checkable
class ResponseObserver(Protocol):
    """Optional non-blocking response-observation contract.

    Each call returns one snapshot immediately. Waiting, polling cadence and
    overall deadlines are owned by Core, not by the adapter.
    """

    def get_response(
        self, message: "MessageEnvelope", idempotency_key: str
    ) -> AdapterResponse: ...
