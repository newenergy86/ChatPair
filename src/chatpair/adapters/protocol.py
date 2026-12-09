"""Provider-neutral adapter contract for message submission."""
from dataclasses import dataclass
from enum import StrEnum

from chatpair.models.message import MessageType


class DeliveryOutcome(StrEnum):
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    DELIVERY_UNKNOWN = "DELIVERY_UNKNOWN"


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


class AdapterDeliveryError(Exception):
    """The adapter can prove that submission did not take place."""


class DeliveryUnknownError(Exception):
    """Submission may have taken place, but the adapter cannot confirm it."""


class AdapterTimeoutError(DeliveryUnknownError):
    """The adapter timed out after submission may have started."""

