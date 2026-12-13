import sqlite3
import pytest

from chatpair.adapters.mock import MockAdapter, MockFault, MockReply
from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.adapters.protocol import (
    AdapterDeliveryError, AdapterReply, AdapterResponse, AdapterResponseState,
    AdapterResult, AdapterTimeoutError, DeliveryOutcome, DeliveryUnknownError,
    MessageAdapter, ResponseObserver,
)
from chatpair.models.message import MessageType, QueueState
from chatpair.router import MessageRouter
from chatpair.service import create_participant, create_project, create_run
from chatpair.services.state import StateManager


def setup_pair(tmp_path):
    db = tmp_path / "chatpair.sqlite3"
    project = create_project(db, "Messaging")
    a = create_participant(db, project.id, "chat-a", "Engineer", "engineer")
    b = create_participant(db, project.id, "chat-b", "Customer", "customer")
    run = create_run(db, project.id)
    with open_database(db) as connection:
        apply_migrations(connection)
        StateManager(connection).transition(run.id, "INITIALIZING", reason="Test setup")
        StateManager(connection).transition(run.id, "RUNNING", reason="Test setup")
    router = MessageRouter(db)
    queued = router.enqueue(
        project_id=project.id, run_id=run.id, conversation_id="conversation-a-b",
        sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
        content="Review the requirement.", correlation_id="workflow-001",
        idempotency_key="task-001",
    )
    return db, project, a, b, run, router, queued


def test_message_envelope_persists_and_routes_a_to_b_to_a(tmp_path):
    db, project, a, b, run, router, first = setup_pair(tmp_path)
    adapter_b = MockAdapter(lambda message: MockReply(MessageType.ANSWER, "Requirement is clear."))
    adapter_a = MockAdapter()
    delivered_first = router.dispatch_next({b.id: adapter_b, a.id: adapter_a})
    assert delivered_first.queue_state == QueueState.DELIVERED
    assert len(adapter_b.received) == 1
    assert adapter_b.received[0].message_id == first.envelope.message_id

    reply = router.dispatch_next({b.id: adapter_b, a.id: adapter_a})
    assert reply.queue_state == QueueState.DELIVERED
    assert len(adapter_a.received) == 1
    assert adapter_a.received[0].message_type == MessageType.ANSWER
    assert adapter_a.received[0].sender_id == b.id
    assert adapter_a.received[0].recipient_id == a.id
    assert adapter_a.received[0].correlation_id == "workflow-001"
    assert adapter_a.received[0].metadata["in_reply_to"] == first.envelope.message_id
    messages = router.list_for_run(project.id, run.id)
    assert len(messages) == 2
    assert [item.queue_state for item in messages] == [QueueState.DELIVERED, QueueState.DELIVERED]


def test_idempotency_returns_existing_message_without_duplicate_queue_item(tmp_path):
    db, project, a, b, run, router, first = setup_pair(tmp_path)
    duplicate = router.enqueue(
        project_id=project.id, run_id=run.id, conversation_id="conversation-a-b",
        sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
        content="Review the requirement.", correlation_id="workflow-001",
        idempotency_key="task-001",
    )
    assert duplicate.envelope.message_id == first.envelope.message_id
    assert len(router.list_for_run(project.id, run.id)) == 1


def test_router_rejects_participant_from_another_project(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    other_project = create_project(db, "Other")
    outsider = create_participant(db, other_project.id, "outsider", "Outsider", "customer")
    with pytest.raises(ValueError, match="enabled participants"):
        router.enqueue(project_id=project.id, run_id=run.id, conversation_id="c",
            sender_id=a.id, recipient_id=outsider.id, message_type=MessageType.TASK,
            content="No", correlation_id="corr", idempotency_key="cross-project")


def test_router_rejects_run_from_another_project(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    other_project = create_project(db, "Other")
    other_run = create_run(db, other_project.id)
    with pytest.raises(ValueError, match="run does not belong"):
        router.enqueue(project_id=project.id, run_id=other_run.id, conversation_id="c",
            sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
            content="No", correlation_id="corr", idempotency_key="wrong-run")


def test_fifo_order_and_empty_queue(tmp_path):
    db, project, a, b, run, router, first = setup_pair(tmp_path)
    second = router.enqueue(project_id=project.id, run_id=run.id, conversation_id="c",
        sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
        content="second", correlation_id="2", idempotency_key="fifo-2")
    adapter = MockAdapter()
    router.dispatch_next({b.id: adapter})
    router.dispatch_next({b.id: adapter})
    assert [m.content for m in adapter.received] == ["Review the requirement.", "second"]
    assert router.dispatch_next({b.id: adapter}) is None


def test_missing_adapter_is_a_definite_failure(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    result = router.dispatch_next({})
    assert result.queue_state == QueueState.FAILED
    assert "No adapter" in result.error


def test_mock_adapter_success_returns_typed_receipt(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(reply=MockReply(MessageType.ANSWER, "Accepted"))
    result = adapter.send_message(queued.envelope, queued.idempotency_key)
    assert isinstance(result, AdapterResult)
    assert result.outcome == DeliveryOutcome.DELIVERED
    assert result.reply.content == "Accepted"
    assert result.response_complete is True




def test_router_passes_persisted_idempotency_key_to_adapter(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)

    class CapturingAdapter:
        def __init__(self):
            self.key = None
        def send_message(self, message, idempotency_key):
            self.key = idempotency_key
            return AdapterResult(outcome=DeliveryOutcome.DELIVERED)

    adapter = CapturingAdapter()
    result = router.dispatch_next({b.id: adapter})
    assert result.queue_state == QueueState.DELIVERED
    assert adapter.key == queued.idempotency_key

def test_mock_adapter_implements_v1_message_adapter_protocol(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(reply=MockReply(MessageType.ANSWER, "Accepted"))
    assert isinstance(adapter, MessageAdapter)
    result = adapter.send_message(queued.envelope, queued.idempotency_key)
    assert result.outcome == DeliveryOutcome.DELIVERED


def test_mock_adapter_idempotency_key_prevents_duplicate_submission(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(reply=MockReply(MessageType.ANSWER, "Accepted"))
    first = adapter.send_message(queued.envelope, queued.idempotency_key)
    second = adapter.send_message(queued.envelope, queued.idempotency_key)
    assert second is first
    assert adapter.calls == 1
    assert len(adapter.received) == 1


def test_mock_adapter_rejects_idempotency_key_reuse_for_different_message(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    second_message = router.enqueue(
        project_id=project.id, run_id=run.id, conversation_id="conversation-a-b",
        sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
        content="Another task", correlation_id="workflow-002", idempotency_key="task-002")
    adapter = MockAdapter()
    adapter.send_message(queued.envelope, "same-key")
    with pytest.raises(ValueError, match="different message"):
        adapter.send_message(second_message.envelope, "same-key")


def test_mock_adapter_ambiguous_submission_is_not_repeated_for_same_key(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(fault=MockFault.AMBIGUOUS)
    with pytest.raises(DeliveryUnknownError):
        adapter.send_message(queued.envelope, queued.idempotency_key)
    with pytest.raises(DeliveryUnknownError):
        adapter.send_message(queued.envelope, queued.idempotency_key)
    assert adapter.calls == 1
    assert len(adapter.received) == 1

def test_mock_adapter_delay_uses_injected_sleeper(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    delays = []
    adapter = MockAdapter(fault=MockFault.DELAY, delay_seconds=1.75,
                          sleeper=delays.append, reply=MockReply(MessageType.ANSWER, "Delayed"))
    result = router.dispatch_next({b.id: adapter})
    assert delays == [1.75]
    assert result.queue_state == QueueState.DELIVERED
    assert len(router.list_for_run(project.id, run.id)) == 2


def test_mock_adapter_timeout_is_ambiguous_and_not_retried(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(fault=MockFault.TIMEOUT)
    result = router.dispatch_next({b.id: adapter})
    assert result.queue_state == QueueState.DELIVERY_UNKNOWN
    assert adapter.calls == 1
    assert router.dispatch_next({b.id: adapter}) is None
    assert adapter.calls == 1


def test_mock_adapter_definite_failure_is_failed_and_not_retried(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(fault=MockFault.FAILURE)
    result = router.dispatch_next({b.id: adapter})
    assert result.queue_state == QueueState.FAILED
    assert adapter.calls == 1
    assert adapter.received == []
    assert router.dispatch_next({b.id: adapter}) is None
    assert adapter.calls == 1


def test_partial_response_is_not_forwarded_as_complete_answer(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(
        fault=MockFault.PARTIAL_RESPONSE,
        reply=MockReply(MessageType.ANSWER, "This answer is incomplete"),
    )
    result = router.dispatch_next({b.id: adapter})
    assert result.queue_state == QueueState.DELIVERED
    assert len(router.list_for_run(project.id, run.id)) == 1
    assert router.dispatch_next({a.id: MockAdapter()}) is None


def test_ambiguous_delivery_is_not_retried(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    class AmbiguousAdapter:
        def __init__(self):
            self.calls = 0
        def send_message(self, message, idempotency_key):
            self.calls += 1
            raise DeliveryUnknownError("cannot confirm submission")
    adapter = AmbiguousAdapter()
    result = router.dispatch_next({b.id: adapter})
    assert result.queue_state == QueueState.DELIVERY_UNKNOWN
    assert adapter.calls == 1
    assert router.dispatch_next({b.id: adapter}) is None
    assert adapter.calls == 1


def test_unclassified_exception_is_treated_as_ambiguous(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    class BrokenAdapter:
        def __init__(self):
            self.calls = 0
        def send_message(self, message, idempotency_key):
            self.calls += 1
            raise RuntimeError("connection reset after request")
    adapter = BrokenAdapter()
    result = router.dispatch_next({b.id: adapter})
    assert result.queue_state == QueueState.DELIVERY_UNKNOWN
    assert adapter.calls == 1
    assert router.dispatch_next({b.id: adapter}) is None
    assert adapter.calls == 1


def test_invalid_adapter_return_is_ambiguous_not_a_retry_signal(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    class InvalidAdapter:
        def send_message(self, message, idempotency_key):
            return "OK"
    result = router.dispatch_next({b.id: InvalidAdapter()})
    assert result.queue_state == QueueState.DELIVERY_UNKNOWN


def test_adapter_result_validation():
    with pytest.raises(ValueError):
        AdapterResult(outcome=DeliveryOutcome.DELIVERED, error="contradiction")
    with pytest.raises(ValueError):
        AdapterResult(outcome=DeliveryOutcome.FAILED)


def test_message_schema_rejects_unknown_message_type(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    with sqlite3.connect(db) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("""INSERT INTO messages
                (id,project_id,run_id,conversation_id,sender_id,recipient_id,message_type,
                 content,correlation_id,idempotency_key,metadata_json,created_at)
                 VALUES ('bad',?,?,?,?,?,'UNRECOGNIZED','x','c','bad','{}','2026-01-01T00:00:00Z')""",
                (project.id,run.id,"c",a.id,b.id))



def test_router_does_not_dispatch_when_run_is_paused(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    with open_database(db) as connection:
        StateManager(connection).pause(run.id, reason="Pause before dispatch")
    adapter = MockAdapter()
    assert router.dispatch_next({b.id: adapter}) is None
    assert adapter.calls == 0
    assert router.get(queued.envelope.message_id).queue_state == QueueState.QUEUED


def test_router_enforces_handoff_limit_before_second_delivery(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    with open_database(db) as connection:
        connection.execute("UPDATE runs SET max_handoffs=1 WHERE id=?", (run.id,))
        connection.commit()
    first_adapter = MockAdapter(reply=MockReply(MessageType.ANSWER, "Reply"))
    first = router.dispatch_next({b.id: first_adapter})
    assert first.queue_state == QueueState.DELIVERED
    assert first_adapter.calls == 1
    reply = next(m for m in router.list_for_run(project.id, run.id) if m.envelope.sender_id == b.id)
    second_adapter = MockAdapter()
    result = router.dispatch_next({a.id: second_adapter})
    assert result.envelope.message_id == reply.envelope.message_id
    assert result.queue_state == QueueState.QUEUED
    assert second_adapter.calls == 0
    with open_database(db) as connection:
        row = connection.execute("SELECT status,handoff_count FROM runs WHERE id=?", (run.id,)).fetchone()
    assert row["status"] == "PAUSED"
    assert row["handoff_count"] == 1


def test_unknown_delivery_pauses_run_and_preserves_no_retry(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(fault=MockFault.AMBIGUOUS)
    result = router.dispatch_next({b.id: adapter})
    assert result.queue_state == QueueState.DELIVERY_UNKNOWN
    with open_database(db) as connection:
        row = connection.execute("SELECT status FROM runs WHERE id=?", (run.id,)).fetchone()
    assert row["status"] == "PAUSED"
    assert router.dispatch_next({b.id: adapter}) is None
    assert adapter.calls == 1


def test_router_detects_repeated_directed_handoff_cycle(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter_b = MockAdapter(reply=MockReply(MessageType.ANSWER, "B reply"))
    adapter_a = MockAdapter(reply=MockReply(MessageType.ANSWER, "A reply"))
    assert router.dispatch_next({b.id: adapter_b}).queue_state == QueueState.DELIVERED
    assert router.dispatch_next({a.id: adapter_a}).queue_state == QueueState.DELIVERED
    third = router.dispatch_next({b.id: adapter_b})
    assert third.queue_state == QueueState.QUEUED
    assert adapter_b.calls == 1
    with open_database(db) as connection:
        run_row = connection.execute("SELECT status,handoff_count FROM runs WHERE id=?", (run.id,)).fetchone()
        cycle_events = connection.execute(
            "SELECT COUNT(*) FROM events WHERE run_id=? AND event_type='HANDOFF_CYCLE_DETECTED'",
            (run.id,),
        ).fetchone()[0]
    assert run_row["status"] == "PAUSED"
    assert run_row["handoff_count"] == 2
    assert cycle_events == 1


def test_paused_run_does_not_block_queue_for_another_running_run(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    with open_database(db) as connection:
        StateManager(connection).pause(run.id, reason="Pause this run")
    second_run = create_run(db, project.id)
    with open_database(db) as connection:
        StateManager(connection).transition(second_run.id, "INITIALIZING", reason="Test setup")
        StateManager(connection).transition(second_run.id, "RUNNING", reason="Test setup")
    second_message = router.enqueue(
        project_id=project.id, run_id=second_run.id, conversation_id="conversation-2",
        sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
        content="Independent task", correlation_id="workflow-2", idempotency_key="task-2")
    adapter = MockAdapter()
    result = router.dispatch_next({b.id: adapter})
    assert result.envelope.message_id == second_message.envelope.message_id
    assert result.queue_state == QueueState.DELIVERED
    assert router.get(queued.envelope.message_id).queue_state == QueueState.QUEUED


def test_mock_adapter_implements_lifecycle_contract():
    from chatpair.adapters.protocol import (
        AdapterConnectionState, AdapterHealth, AdapterLifecycle,
    )

    adapter = MockAdapter()
    assert isinstance(adapter, AdapterLifecycle)
    assert adapter.connection_state == AdapterConnectionState.CONNECTED
    assert adapter.health_check() == AdapterHealth(AdapterConnectionState.CONNECTED)
    assert adapter.health_check().is_healthy is True


def test_mock_adapter_disconnect_and_reconnect_are_idempotent():
    from chatpair.adapters.protocol import AdapterConnectionState

    adapter = MockAdapter()
    adapter.disconnect()
    adapter.disconnect()
    assert adapter.connection_state == AdapterConnectionState.DISCONNECTED
    assert adapter.health_check().is_healthy is False

    adapter.connect()
    adapter.connect()
    assert adapter.connection_state == AdapterConnectionState.CONNECTED
    assert adapter.health_check().is_healthy is True


def test_mock_adapter_rejects_send_while_disconnected_without_submission(tmp_path):
    from chatpair.adapters.protocol import AdapterDeliveryError

    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter()
    adapter.disconnect()

    with pytest.raises(AdapterDeliveryError, match="disconnected"):
        adapter.send_message(queued.envelope, queued.idempotency_key)

    assert adapter.calls == 0
    assert adapter.received == []


def test_mock_adapter_can_send_after_reconnect(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(reply=MockReply(MessageType.ANSWER, "Reconnected"))
    adapter.disconnect()
    adapter.connect()

    result = adapter.send_message(queued.envelope, queued.idempotency_key)

    assert result.outcome == DeliveryOutcome.DELIVERED
    assert result.reply.content == "Reconnected"
    assert adapter.calls == 1



def test_mock_adapter_implements_optional_response_observer(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(reply=MockReply(MessageType.ANSWER, "Completed"))
    assert isinstance(adapter, ResponseObserver)
    adapter.send_message(queued.envelope, queued.idempotency_key)
    snapshot = adapter.get_response(queued.envelope, queued.idempotency_key)
    assert snapshot.state == AdapterResponseState.COMPLETE
    assert snapshot.reply.content == "Completed"


def test_mock_adapter_response_can_be_pending_then_complete_without_resend(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(
        fault=MockFault.PENDING_RESPONSE,
        pending_polls=2,
        reply=MockReply(MessageType.ANSWER, "Eventually complete"),
    )
    sent = adapter.send_message(queued.envelope, queued.idempotency_key)
    assert sent.outcome == DeliveryOutcome.DELIVERED
    assert sent.response_complete is False

    first = adapter.get_response(queued.envelope, queued.idempotency_key)
    second = adapter.get_response(queued.envelope, queued.idempotency_key)
    third = adapter.get_response(queued.envelope, queued.idempotency_key)

    assert first.state == AdapterResponseState.PENDING
    assert second.state == AdapterResponseState.PENDING
    assert third.state == AdapterResponseState.COMPLETE
    assert third.reply.content == "Eventually complete"
    assert adapter.calls == 1
    assert len(adapter.received) == 1


def test_mock_adapter_completed_response_observation_is_idempotent(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(reply=MockReply(MessageType.ANSWER, "Stable"))
    adapter.send_message(queued.envelope, queued.idempotency_key)

    first = adapter.get_response(queued.envelope, queued.idempotency_key)
    second = adapter.get_response(queued.envelope, queued.idempotency_key)

    assert first == second
    assert first.state == AdapterResponseState.COMPLETE
    assert adapter.calls == 1


def test_mock_adapter_partial_response_remains_pending(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(
        fault=MockFault.PARTIAL_RESPONSE,
        reply=MockReply(MessageType.ANSWER, "Partial content must not escape"),
    )
    result = adapter.send_message(queued.envelope, queued.idempotency_key)
    assert result.response_complete is False

    observed = adapter.get_response(queued.envelope, queued.idempotency_key)
    assert observed.state == AdapterResponseState.PENDING
    assert observed.reply is None


def test_mock_adapter_rejects_response_lookup_for_wrong_message_or_key(tmp_path):
    db, project, a, b, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(reply=MockReply(MessageType.ANSWER, "Known response"))
    adapter.send_message(queued.envelope, queued.idempotency_key)

    with pytest.raises(ValueError, match="no response record"):
        adapter.get_response(queued.envelope, "wrong-key")

    second = router.enqueue(
        project_id=project.id, run_id=run.id, conversation_id="conversation-a-b",
        sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
        content="Second task", correlation_id="workflow-002", idempotency_key="task-002",
    )
    with pytest.raises(ValueError, match="no response record"):
        adapter.get_response(second.envelope, queued.idempotency_key)


def test_adapter_response_validation_enforces_typed_terminal_states():
    with pytest.raises(ValueError, match="must include an error"):
        AdapterResponse(state=AdapterResponseState.FAILED)
    with pytest.raises(ValueError, match="must include an error"):
        AdapterResponse(state=AdapterResponseState.UNKNOWN)
    with pytest.raises(ValueError, match="only a complete response"):
        AdapterResponse(
            state=AdapterResponseState.PENDING,
            reply=AdapterReply(MessageType.ANSWER, "Not complete"),
        )
    with pytest.raises(ValueError, match="cannot contain an error"):
        AdapterResponse(state=AdapterResponseState.PENDING, error="Contradiction")

    failed = AdapterResponse(state=AdapterResponseState.FAILED, error="Generation failed")
    unknown = AdapterResponse(state=AdapterResponseState.UNKNOWN, error="Cannot determine state")
    assert failed.state == AdapterResponseState.FAILED
    assert unknown.state == AdapterResponseState.UNKNOWN

def test_owner_can_enqueue_and_dispatch_to_enabled_participant_without_fake_sender(tmp_path):
    db, project, engineer, customer, run, router, _ = setup_pair(tmp_path)
    owner_message = router.enqueue_owner(
        project_id=project.id, run_id=run.id, conversation_id="owner-thread",
        recipient_id=customer.id, message_type=MessageType.TASK, content="Owner request",
        correlation_id="owner-corr", idempotency_key="owner-task-1")
    assert owner_message.envelope.sender_type == "human_owner"
    assert owner_message.envelope.sender_id is None
    router.dispatch_next({customer.id: MockAdapter()})  # drain the fixture's earlier participant message
    adapter = MockAdapter(reply=MockReply(MessageType.ANSWER, "Customer response"))
    delivered = router.dispatch_next({customer.id: adapter})
    assert delivered.queue_state == QueueState.DELIVERED
    assert adapter.received[0].sender_type == "human_owner"
    assert adapter.received[0].sender_id is None
    with open_database(db) as connection:
        handoff = connection.execute(
            "SELECT sender_type,sender_id,recipient_id FROM run_handoffs WHERE message_id=?",
            (owner_message.envelope.message_id,)).fetchone()
        reply_event = connection.execute(
            "SELECT actor_type,actor_id,reason FROM events WHERE event_type='OWNER_REPLY_RECEIVED'").fetchone()
    assert tuple(handoff) == ("human_owner", None, customer.id)
    assert tuple(reply_event[:2]) == ("participant", customer.id)
    assert reply_event["reason"] == "Customer response"


def test_system_actor_can_dispatch_and_capture_reply_without_impersonation(tmp_path):
    db, project, engineer, customer, run, router, _ = setup_pair(tmp_path)
    message = router.enqueue_system(
        project_id=project.id, run_id=run.id, conversation_id="orchestration",
        recipient_id=engineer.id, message_type=MessageType.TASK,
        content="Execute the assigned engineering task.",
        correlation_id="orchestration-corr", idempotency_key="system-task-001",
        metadata={"workflow_task_id": "task-001", "role": "engineer"},
    )
    assert message.envelope.sender_type == "system"
    assert message.envelope.sender_id is None
    adapter = MockAdapter(reply=MockReply(MessageType.RESULT, "Task result"))
    # Drain the participant fixture message, then deliver the system instruction.
    router.dispatch_next({customer.id: MockAdapter()})
    delivered = router.dispatch_next({engineer.id: adapter})
    assert delivered.queue_state == QueueState.DELIVERED
    assert adapter.received[0].sender_type == "system"
    assert adapter.received[0].sender_id is None
    with open_database(db) as connection:
        handoff = connection.execute(
            "SELECT sender_type,sender_id,recipient_id FROM run_handoffs WHERE message_id=?",
            (message.envelope.message_id,),
        ).fetchone()
        reply_event = connection.execute(
            "SELECT actor_type,actor_id,reason FROM events WHERE event_type='SYSTEM_REPLY_RECEIVED'"
        ).fetchone()
    assert tuple(handoff) == ("system", None, engineer.id)
    assert tuple(reply_event[:2]) == ("participant", engineer.id)
    assert reply_event["reason"] == "Task result"
    assert len(router.list_for_run(project.id, run.id)) == 2  # system reply is captured as an event, not misrouted


def test_owner_message_rejects_disabled_or_foreign_recipient(tmp_path):
    db, project, engineer, customer, run, router, _ = setup_pair(tmp_path)
    with open_database(db) as connection:
        connection.execute("UPDATE participants SET enabled=0 WHERE id=?", (customer.id,))
    with pytest.raises(ValueError, match="enabled participant"):
        router.enqueue_owner(project_id=project.id,run_id=run.id,conversation_id="owner",
            recipient_id=customer.id,message_type=MessageType.TASK,content="x",
            correlation_id="c",idempotency_key="owner-disabled")
