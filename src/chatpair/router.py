"""Deterministic project-scoped message router and serialized queue dispatcher."""
from contextlib import closing
from pathlib import Path
from typing import Mapping

from chatpair.adapters.protocol import (
    AdapterDeliveryError,
    AdapterResult,
    DeliveryOutcome,
    DeliveryUnknownError,
    MessageAdapter,
    ResponseObserver,
)
from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.models.message import MessageEnvelope, MessageType, QueueState, QueuedMessage
from chatpair.repositories.messages import MessageRepository
from chatpair.services.state import StateManager
from chatpair.services.turns import TurnController, TurnCycleDetected, TurnLimitExceeded
from chatpair.services.response_waits import ResponseWaitManager
from chatpair.services.adapter_manager import AdapterManager
from chatpair.adapters.registry import AdapterRegistry


class MessageRouter:
    def __init__(self, database_path: Path, adapters=None, *, migrations_managed: bool = False):
        self.database_path = Path(database_path)
        self.migrations_managed = migrations_managed
        self.adapter_manager = self._manager(adapters) if adapters is not None else None

    def _ensure_schema(self, connection) -> None:
        if not self.migrations_managed:
            apply_migrations(connection)

    def _manager(self, adapters=None) -> AdapterManager:
        if adapters is not None:
            return AdapterManager(adapters)
        if self.adapter_manager is None:
            raise ValueError("No runtime adapter registry configured")
        return self.adapter_manager

    def enqueue(self, *, project_id: str, run_id: str, conversation_id: str,
                sender_id: str, recipient_id: str, message_type: MessageType,
                content: str, correlation_id: str, idempotency_key: str,
                metadata: dict | None = None) -> QueuedMessage:
        with closing(open_database(self.database_path)) as connection:
            self._ensure_schema(connection)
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

    def enqueue_owner(self, *, project_id: str, run_id: str, conversation_id: str,
                      recipient_id: str, message_type: MessageType, content: str,
                      correlation_id: str, idempotency_key: str,
                      metadata: dict | None = None) -> QueuedMessage:
        """Queue a message from the authenticated human owner to an enabled participant."""
        with closing(open_database(self.database_path)) as connection:
            self._ensure_schema(connection)
            if connection.execute(
                "SELECT 1 FROM runs WHERE id=? AND project_id=?", (run_id, project_id)
            ).fetchone() is None:
                raise ValueError("run does not belong to project")
            recipient = connection.execute(
                "SELECT enabled FROM participants WHERE id=? AND project_id=?",
                (recipient_id, project_id),
            ).fetchone()
            if recipient is None or not recipient["enabled"]:
                raise ValueError("recipient must be an enabled participant in the project")
            repo = MessageRepository(connection)
            existing = repo.get_by_idempotency(project_id, run_id, idempotency_key)
            if existing is not None:
                return existing
            return repo.enqueue(
                project_id=project_id, run_id=run_id, conversation_id=conversation_id,
                sender_id=None, sender_type="human_owner", recipient_id=recipient_id,
                message_type=message_type, content=content, correlation_id=correlation_id,
                idempotency_key=idempotency_key, metadata=metadata,
            )

    def enqueue_system(self, *, project_id: str, run_id: str, conversation_id: str,
                       recipient_id: str, message_type: MessageType, content: str,
                       correlation_id: str, idempotency_key: str,
                       metadata: dict | None = None) -> QueuedMessage:
        """Queue an orchestration instruction with an explicit system actor identity."""
        with closing(open_database(self.database_path)) as connection:
            self._ensure_schema(connection)
            if connection.execute(
                "SELECT 1 FROM runs WHERE id=? AND project_id=?", (run_id, project_id)
            ).fetchone() is None:
                raise ValueError("run does not belong to project")
            recipient = connection.execute(
                "SELECT enabled FROM participants WHERE id=? AND project_id=?",
                (recipient_id, project_id),
            ).fetchone()
            if recipient is None or not recipient["enabled"]:
                raise ValueError("recipient must be an enabled participant in the project")
            repo = MessageRepository(connection)
            existing = repo.get_by_idempotency(project_id, run_id, idempotency_key)
            if existing is not None:
                return existing
            return repo.enqueue(
                project_id=project_id, run_id=run_id, conversation_id=conversation_id,
                sender_id=None, sender_type="system", recipient_id=recipient_id,
                message_type=message_type, content=content, correlation_id=correlation_id,
                idempotency_key=idempotency_key, metadata=metadata,
            )

    def get(self, message_id: str) -> QueuedMessage | None:
        with closing(open_database(self.database_path)) as connection:
            self._ensure_schema(connection)
            return MessageRepository(connection).get(message_id)

    def list_for_run(self, project_id: str, run_id: str) -> list[QueuedMessage]:
        with closing(open_database(self.database_path)) as connection:
            self._ensure_schema(connection)
            return MessageRepository(connection).list_for_run(project_id, run_id)

    def dispatch_next(self, adapters: Mapping[str, MessageAdapter] | AdapterRegistry | None = None, *, project_id: str | None = None,
                      run_id: str | None = None) -> QueuedMessage | None:
        with closing(open_database(self.database_path)) as connection:
            self._ensure_schema(connection)
            repo = MessageRepository(connection)
            queued = repo.next_queued(project_id=project_id, run_id=run_id)
            if queued is None:
                return None
            envelope = queued.envelope
            run = connection.execute(
                "SELECT status FROM runs WHERE id=? AND project_id=?",
                (envelope.run_id, envelope.project_id),
            ).fetchone()
            if run is None or run["status"] != "RUNNING":
                return None
            adapter_manager = self._manager(adapters)
            adapter = adapter_manager.get(envelope.recipient_id)
            if adapter is None:
                repo.set_state(envelope.message_id, QueueState.FAILED, "No adapter registered for recipient")
                StateManager(connection).pause(
                    envelope.run_id, reason="No adapter registered for recipient",
                    actor_type="system",
                )
                return repo.get(envelope.message_id)
            try:
                sender_label = envelope.sender_id or ("owner" if envelope.sender_type == "human_owner" else "system")
                TurnController(connection).begin_handoff(
                    envelope.run_id, reason=f"{envelope.sender_type}:{sender_label} -> {envelope.recipient_id}",
                    message_id=envelope.message_id, sender_id=envelope.sender_id,
                    sender_type=envelope.sender_type, recipient_id=envelope.recipient_id,
                    correlation_id=envelope.correlation_id,
                )
            except (TurnLimitExceeded, TurnCycleDetected):
                return repo.get(envelope.message_id)

        try:
            adapter = adapter_manager.prepare_for_use(envelope.recipient_id)
            if adapter is None:
                raise AdapterDeliveryError("No adapter registered for recipient")
            adapter_result = adapter.send_message(envelope, queued.idempotency_key)
            if not isinstance(adapter_result, AdapterResult):
                raise DeliveryUnknownError("adapter returned an invalid result; delivery cannot be confirmed")
        except AdapterDeliveryError as exc:
            state, error, reply, response_complete = QueueState.FAILED, str(exc), None, False
        except DeliveryUnknownError as exc:
            state, error, reply, response_complete = QueueState.DELIVERY_UNKNOWN, str(exc), None, False
        except Exception as exc:
            # An unexpected transport exception may occur after submission.
            # Do not assume failure and risk an unsafe duplicate resend.
            state, error, reply, response_complete = QueueState.DELIVERY_UNKNOWN, f"Unclassified adapter exception: {exc}", None, False
        else:
            if adapter_result.outcome == DeliveryOutcome.DELIVERED:
                state, error = QueueState.DELIVERED, None
                response_complete = adapter_result.response_complete
                reply = adapter_result.reply if response_complete else None
            elif adapter_result.outcome == DeliveryOutcome.FAILED:
                state, error, reply, response_complete = QueueState.FAILED, adapter_result.error, None, False
            else:
                state, error, reply, response_complete = QueueState.DELIVERY_UNKNOWN, adapter_result.error, None, False

        with closing(open_database(self.database_path)) as connection:
            self._ensure_schema(connection)
            repo = MessageRepository(connection)
            TurnController(connection).finish_handoff(
                envelope.run_id, envelope.message_id, queue_state=state,
                error=error, response_complete=response_complete,
                response_wait_interval_seconds=(
                    1.0 if state == QueueState.DELIVERED and not response_complete
                    and isinstance(adapter, ResponseObserver) else None
                ),
            )
            result = repo.get(envelope.message_id)

        # A non-blocking observer wait was persisted atomically with the delivery receipt.
        # A partial response is not a complete ANSWER and must not enter the queue.
        if state == QueueState.DELIVERED and reply is not None:
            if envelope.sender_type in {"human_owner", "system"}:
                event_type = "OWNER_REPLY_RECEIVED" if envelope.sender_type == "human_owner" else "SYSTEM_REPLY_RECEIVED"
                with closing(open_database(self.database_path)) as connection:
                    self._ensure_schema(connection)
                    with connection:
                        connection.execute(
                            """INSERT INTO events(id,project_id,run_id,event_type,actor_type,actor_id,
                               target_type,target_id,outcome,reason,payload_json,created_at)
                               VALUES(?,?,?,?,'participant',?,'message',?,'success',?,?,?)""",
                            (str(__import__("uuid").uuid4()), envelope.project_id, envelope.run_id,
                             event_type, envelope.recipient_id, envelope.message_id, reply.content,
                             __import__("json").dumps({"in_reply_to": envelope.message_id,
                                 "message_type": reply.message_type.value,
                                 "workflow_task_id": (envelope.metadata or {}).get("workflow_task_id"),
                                 "workflow_stage_id": (envelope.metadata or {}).get("workflow_stage_id")}, ensure_ascii=False),
                             __import__("chatpair.services.state", fromlist=["utc_now"]).utc_now()),
                        )
            else:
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



    def poll_response_wait(self, message_id: str, adapters: Mapping[str, MessageAdapter] | AdapterRegistry | None = None) -> dict:
        """Poll one due response snapshot for a delivered message; never resubmit it."""
        queued = self.get(message_id)
        if queued is None:
            raise ValueError("message not found")
        adapter_manager = self._manager(adapters)
        adapter = adapter_manager.get(queued.envelope.recipient_id)
        if adapter is None or not isinstance(adapter, ResponseObserver):
            raise ValueError("recipient adapter does not support response observation")
        adapter = adapter_manager.prepare_for_use(queued.envelope.recipient_id)
        return ResponseWaitManager(
            self.database_path, migrations_managed=self.migrations_managed
        ).poll_once(message_id, adapter)


    def poll_due_responses(self, adapters: Mapping[str, MessageAdapter] | AdapterRegistry | None = None, *, limit: int = 100) -> list[dict]:
        """Advance due response waits once; intended for a bounded Core scheduler tick."""
        manager = ResponseWaitManager(
            self.database_path, migrations_managed=self.migrations_managed
        )
        # Resolve the manager once so a project-scoped registry is reused for
        # every due wait, just as it is for dispatch and single-wait polling.
        adapter_manager = self._manager(adapters)
        results = []
        for wait in manager.list_due(limit=limit):
            queued = self.get(wait["message_id"])
            if queued is None:
                continue
            adapter = adapter_manager.get(queued.envelope.recipient_id)
            if adapter is None or not isinstance(adapter, ResponseObserver):
                continue
            adapter = adapter_manager.prepare_for_use(queued.envelope.recipient_id)
            results.append(manager.poll_once(wait["message_id"], adapter))
        return results
