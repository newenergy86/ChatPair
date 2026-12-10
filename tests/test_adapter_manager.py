from chatpair.adapters.mock import MockAdapter, MockReply
from chatpair.adapters.protocol import (
    AdapterConnectionError,
    AdapterConnectionState,
    AdapterHealth,
    AdapterResult,
    DeliveryOutcome,
)
from chatpair.models.message import MessageType, QueueState
from chatpair.router import MessageRouter
from chatpair.services.adapter_manager import AdapterManager
from chatpair.services.state import StateManager
from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.service import create_participant, create_project, create_run


def setup_pair(tmp_path):
    db = tmp_path / "chatpair.sqlite3"
    project = create_project(db, "Adapter manager")
    sender = create_participant(db, project.id, "engineer", "Engineer", "engineer")
    recipient = create_participant(db, project.id, "customer", "Customer", "customer")
    run = create_run(db, project.id)
    with open_database(db) as connection:
        apply_migrations(connection)
        StateManager(connection).transition(run.id, "INITIALIZING", reason="test")
        StateManager(connection).transition(run.id, "RUNNING", reason="test")
    router = MessageRouter(db)
    queued = router.enqueue(
        project_id=project.id,
        run_id=run.id,
        conversation_id="conversation",
        sender_id=sender.id,
        recipient_id=recipient.id,
        message_type=MessageType.TASK,
        content="Test request",
        correlation_id="adapter-manager-test",
        idempotency_key="adapter-manager-1",
    )
    return db, project, sender, recipient, run, router, queued


def test_manager_reports_lifecycle_health_without_inventing_legacy_health():
    lifecycle_adapter = MockAdapter()
    class SendOnlyAdapter:
        def send_message(self, message, idempotency_key):
            return AdapterResult(outcome=DeliveryOutcome.DELIVERED)

    manager = AdapterManager({"lifecycle": lifecycle_adapter, "legacy": SendOnlyAdapter()})
    snapshot = manager.health_snapshot()

    assert snapshot["lifecycle"].lifecycle_supported is True
    assert snapshot["lifecycle"].health == AdapterHealth(AdapterConnectionState.CONNECTED)
    assert snapshot["legacy"].lifecycle_supported is False
    assert snapshot["legacy"].health is None


def test_manager_connect_disconnect_and_prepare_are_idempotent():
    adapter = MockAdapter()
    manager = AdapterManager({"participant": adapter})

    disconnected = manager.disconnect("participant")
    assert disconnected.state == AdapterConnectionState.DISCONNECTED
    assert manager.health_check("participant").is_healthy is False

    prepared = manager.prepare_for_use("participant")
    assert prepared is adapter
    assert manager.health_check("participant").state == AdapterConnectionState.CONNECTED

    manager.connect("participant")
    assert manager.health_check("participant").is_healthy is True


def test_router_reconnects_lifecycle_adapter_before_sending(tmp_path):
    db, project, sender, recipient, run, router, queued = setup_pair(tmp_path)
    adapter = MockAdapter(reply=MockReply(MessageType.ANSWER, "Connected and ready"))
    adapter.disconnect()

    result = router.dispatch_next({recipient.id: adapter})

    assert result.queue_state == QueueState.DELIVERED
    assert adapter.connection_state == AdapterConnectionState.CONNECTED
    assert adapter.calls == 1
    assert len(adapter.received) == 1


def test_connection_failure_is_definite_and_never_submits_message(tmp_path):
    db, project, sender, recipient, run, router, queued = setup_pair(tmp_path)

    class FailingConnectAdapter(MockAdapter):
        def connect(self):
            raise RuntimeError("simulated connection failure")

    adapter = FailingConnectAdapter()
    adapter.disconnect()
    result = router.dispatch_next({recipient.id: adapter})

    assert result.queue_state == QueueState.FAILED
    assert "connection failed before submission" in result.error
    assert adapter.calls == 0
    assert adapter.received == []
    with open_database(db) as connection:
        state = connection.execute("SELECT status FROM runs WHERE id=?", (run.id,)).fetchone()["status"]
    assert state == "PAUSED"


def test_invalid_lifecycle_health_snapshot_fails_closed():
    class InvalidHealthAdapter:
        def send_message(self, message, idempotency_key):
            return AdapterResult(outcome=DeliveryOutcome.DELIVERED)
        def connect(self):
            pass
        def disconnect(self):
            pass
        def health_check(self):
            return "connected"

    manager = AdapterManager({"participant": InvalidHealthAdapter()})
    try:
        manager.prepare_for_use("participant")
    except AdapterConnectionError as exc:
        assert "invalid health snapshot" in str(exc)
    else:
        raise AssertionError("invalid health snapshot must fail closed")


def test_send_only_adapter_remains_compatible_with_router(tmp_path):
    db, project, sender, recipient, run, router, queued = setup_pair(tmp_path)

    class SendOnlyAdapter:
        def __init__(self):
            self.calls = 0
        def send_message(self, message, idempotency_key):
            self.calls += 1
            return AdapterResult(outcome=DeliveryOutcome.DELIVERED)

    adapter = SendOnlyAdapter()
    result = router.dispatch_next({recipient.id: adapter})

    assert result.queue_state == QueueState.DELIVERED
    assert adapter.calls == 1


def test_adapter_manager_exposes_and_validates_capabilities():
    from chatpair.adapters.registry import AdapterCapabilityError, AdapterRequirements

    class SendOnlyAdapter:
        def send_message(self, message, idempotency_key):
            return AdapterResult(outcome=DeliveryOutcome.DELIVERED)

    manager = AdapterManager({
        "mock": MockAdapter(),
        "send-only": SendOnlyAdapter(),
    })

    assert manager.capabilities("mock").response_observation is True
    assert manager.capabilities("send-only").send is True
    assert manager.capabilities("send-only").lifecycle is False

    manager.validate_requirements(
        "mock",
        AdapterRequirements(send=True, lifecycle=True, response_observation=True),
    )
    try:
        manager.validate_requirements(
            "send-only", AdapterRequirements(response_observation=True)
        )
    except AdapterCapabilityError:
        pass
    else:
        raise AssertionError("missing required capability must fail closed")
