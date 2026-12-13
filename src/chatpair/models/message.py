"""Typed internal message protocol."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

class MessageType(StrEnum):
    TASK = "TASK"
    QUESTION = "QUESTION"
    ANSWER = "ANSWER"
    DECISION_REQUEST = "DECISION_REQUEST"
    DECISION = "DECISION"
    RESULT = "RESULT"
    APPROVAL_REQUEST = "APPROVAL_REQUEST"
    HUMAN_REQUIRED = "HUMAN_REQUIRED"
    COMPLETE = "COMPLETE"
    ERROR = "ERROR"

class QueueState(StrEnum):
    QUEUED = "QUEUED"
    SENDING = "SENDING"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    DELIVERY_UNKNOWN = "DELIVERY_UNKNOWN"
    CANCELLED = "CANCELLED"

@dataclass(frozen=True, slots=True)
class MessageEnvelope:
    message_id: str
    project_id: str
    run_id: str
    conversation_id: str
    sender_id: str | None
    recipient_id: str
    message_type: MessageType
    content: str
    correlation_id: str
    created_at: str
    status: QueueState = QueueState.QUEUED
    metadata: dict[str, Any] = field(default_factory=dict)
    sender_type: str = "participant"

    def __post_init__(self) -> None:
        for name in ("message_id","project_id","run_id","conversation_id","recipient_id","correlation_id","created_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.sender_type not in {"participant", "human_owner", "system"}:
            raise ValueError("sender_type must be participant, human_owner or system")
        if self.sender_type == "participant":
            if not isinstance(self.sender_id, str) or not self.sender_id.strip():
                raise ValueError("participant messages require sender_id")
        elif self.sender_id is not None:
            raise ValueError("human_owner and system messages must not use a participant sender_id")
        try:
            for name in ("message_id","project_id","run_id","recipient_id"):
                UUID(getattr(self, name))
            if self.sender_id is not None:
                UUID(self.sender_id)
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("message, project, run and participant IDs must be UUIDs") from exc
        if self.sender_id is not None and self.sender_id == self.recipient_id:
            raise ValueError("sender_id and recipient_id must be different")
        if not isinstance(self.message_type, MessageType):
            raise ValueError("message_type must be a MessageType")
        if not isinstance(self.status, QueueState):
            raise ValueError("status must be a QueueState")
        if not isinstance(self.content, str) or not self.content.strip():
            raise ValueError("content must be a non-empty string")
        if not isinstance(self.metadata, dict):
            raise ValueError("metadata must be a dictionary")
        try:
            parsed = datetime.fromisoformat(self.created_at.replace("Z","+00:00"))
        except ValueError as exc:
            raise ValueError("created_at must be an ISO-8601 timestamp") from exc
        if parsed.tzinfo is None:
            raise ValueError("created_at must include a timezone")

@dataclass(frozen=True, slots=True)
class QueuedMessage:
    envelope: MessageEnvelope
    idempotency_key: str
    queue_state: QueueState
    enqueued_at: str
    updated_at: str
    error: str | None = None
