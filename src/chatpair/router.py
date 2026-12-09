"""Deterministic project-scoped message router and serialized queue dispatcher."""
from contextlib import closing
from pathlib import Path
from typing import Mapping, Protocol

from chatpair.adapters.protocol import (
    AdapterDeliveryError,
    AdapterResult,
    DeliveryOutcome,
    DeliveryUnknownError,
)
from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.models.message import MessageEnvelope, MessageType, QueueState, QueuedMessage
from chatpair.repositories.messages import MessageRepository


class MessageAdapter(Protocol):
    def send_message(self, message: MessageEnvelope) -> AdapterResult: ...


class MessageRouter:
    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)

    def enqueue(self, *, project_id: str, run_id: str, conversation_id: str,
                sender_id: str, recipient_id: str, message_type: MessageType,
                content: str, correlation_id: str, idempotency_key: str,
                metadata: dict | None = None) -> QueuedMessage:
        with closing(open_database(self.database_path)) as connection:
            apply_migrations(connection)
            if connection.execute(
                "SELECT 1 FROM runs WHERE id=? AND project_id=?", (run_id, project_id)
            ).fetchone() is None:
                raise ValueError("run does not belong to project")
            for participant_id in (sender_id, recipient_id):
                row = connection.execute(
                    "SELECT enabled FROM participants WHERE id=? AND project_id=?",
                    (participant_id, project_id),
                ).fetchone()
                if row is None or not row["enabled"]:
                    raise ValueError("sender and recipient must be enabled participants in the project")
            repo = MessageRepository(connection)
            existing = repo.get_by_idempotency(project_id, run_id, idempotency_key)
            if existing is not None:
                return existing
            return repo.enqueue(
                project_id=project_id, run_id=run_id, conversation_id=conversation_id,
                sender_id=sender_id, recipient_id=recipient_id, message_type=message_type,
                content=content, correlation_id=correlation_id,
                idempotency_key=idempotency_key, metadata=metadata,
            )

    def get(self, message_id: str) -> QueuedMessage | None:
        with closing(open_database(self.database_path)) as connection:
            apply_migrations(connection)
            return MessageRepository(connection).get(message_id)

    def list_for_run(self, project_id: str, run_id: str) -> list[QueuedMessage]:
        with closing(open_database(self.database_path)) as connection:
            apply_migrations(connection)
            return MessageRepository(connection).list_for_run(project_id, run_id)

    def dispatch_next(self, adapters: Mapping[str, MessageAdapter]) -> QueuedMessage | None:
        with closing(open_database(self.database_path)) as connection:
            apply_migrations(connection)
            repo = MessageRepository(connection)
            queued = repo.next_queued()
            if queued is None:
                return None
            envelope = queued.envelope
            adapter = adapters.get(envelope.recipient_id)
            if adapter is None:
                repo.set_state(envelope.message_id, QueueState.FAILED, "No adapter registered for recipient")
                return repo.get(envelope.message_id)
            repo.set_state(envelope.message_id, QueueState.SENDING)

        try:
            adapter_result = adapter.send_message(envelope)
            if not isinstance(adapter_result, AdapterResult):
                raise DeliveryUnknownError("adapter returned an invalid result; delivery cannot be confirmed")
        except AdapterDeliveryError as exc:
            state, error, reply = QueueState.FAILED, str(exc), None
        except DeliveryUnknownError as exc:
            state, error, reply = QueueState.DELIVERY_UNKNOWN, str(exc), None
        except Exception as exc:
            # An unexpected transport exception may occur after submission.
            # Do not assume failure and risk an unsafe duplicate resend.
            state, error, reply = QueueState.DELIVERY_UNKNOWN, f"Unclassified adapter exception: {exc}", None
        else:
            if adapter_result.outcome == DeliveryOutcome.DELIVERED:
                state, error = QueueState.DELIVERED, None
                reply = adapter_result.reply if adapter_result.response_complete else None
            elif adapter_result.outcome == DeliveryOutcome.FAILED:
                state, error, reply = QueueState.FAILED, adapter_result.error, None
            else:
                state, error, reply = QueueState.DELIVERY_UNKNOWN, adapter_result.error, None

        with closing(open_database(self.database_path)) as connection:
            apply_migrations(connection)
            repo = MessageRepository(connection)
            repo.set_state(envelope.message_id, state, error)
            result = repo.get(envelope.message_id)

        # A partial response is not a complete ANSWER and must not enter the queue.
        if state == QueueState.DELIVERED and reply is not None:
            self.enqueue(
                project_id=envelope.project_id, run_id=envelope.run_id,
                conversation_id=envelope.conversation_id,
                sender_id=envelope.recipient_id, recipient_id=envelope.sender_id,
                message_type=reply.message_type, content=reply.content,
                correlation_id=envelope.correlation_id,
                idempotency_key=f"reply:{envelope.message_id}",
                metadata={"in_reply_to": envelope.message_id},
            )
        return result

