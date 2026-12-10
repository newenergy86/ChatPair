from chatpair.db.connection import open_database
from chatpair.models.message import MessageType, QueueState
from chatpair.router import MessageRouter
from chatpair.service import (
    create_participant,
    create_project,
    create_run,
    prepare_project_adapters,
)
from chatpair.services.state import StateManager


def _running_project(tmp_path, adapter_config=None):
    database = tmp_path / "runtime.sqlite3"
    project = create_project(database, "Runtime wiring")
    sender = create_participant(database, project.id, "sender", "Sender", "engineer")
    recipient = create_participant(
        database, project.id, "recipient", "Recipient", "customer",
        adapter_config=adapter_config or {},
    )
    run = create_run(database, project.id)
    with open_database(database) as connection:
        StateManager(connection).transition(run.id, "INITIALIZING", reason="setup")
        StateManager(connection).transition(run.id, "RUNNING", reason="setup")
    return database, project, sender, recipient, run


def test_router_uses_one_project_registry_for_dispatch_without_per_call_mapping(tmp_path):
    database, project, sender, recipient, run = _running_project(tmp_path)
    registry = prepare_project_adapters(database, project.id)
    router = MessageRouter(database, registry)
    queued = router.enqueue(
        project_id=project.id, run_id=run.id, conversation_id="runtime",
        sender_id=sender.id, recipient_id=recipient.id, message_type=MessageType.TASK,
        content="Check this", correlation_id="runtime", idempotency_key="runtime-1",
    )

    delivered = router.dispatch_next(project_id=project.id, run_id=run.id)

    assert delivered.queue_state == QueueState.DELIVERED
    assert registry.get(recipient.id).calls == 1
    reply = router.list_for_run(project.id, run.id)
    assert len(reply) == 2
    assert reply[1].envelope.content == "Mock response: Check this"


def test_router_requires_runtime_registry_when_no_legacy_mapping_is_supplied(tmp_path):
    database, project, sender, recipient, run = _running_project(tmp_path)
    router = MessageRouter(database)
    router.enqueue(
        project_id=project.id, run_id=run.id, conversation_id="runtime",
        sender_id=sender.id, recipient_id=recipient.id, message_type=MessageType.TASK,
        content="Check this", correlation_id="runtime", idempotency_key="runtime-2",
    )

    try:
        router.dispatch_next(project_id=project.id, run_id=run.id)
    except ValueError as exc:
        assert "No runtime adapter registry" in str(exc)
    else:
        raise AssertionError("dispatch without adapters or registry must fail closed")


def test_runtime_registry_is_rebuilt_from_persisted_config_after_restart(tmp_path):
    database, project, sender, recipient, run = _running_project(
        tmp_path, {"fault": "PENDING_RESPONSE", "pending_polls": 3}
    )
    first_registry = prepare_project_adapters(database, project.id)
    first_adapter = first_registry.get(recipient.id)
    first_adapter.disconnect()

    rebuilt_registry = prepare_project_adapters(database, project.id)
    rebuilt_adapter = rebuilt_registry.get(recipient.id)

    assert rebuilt_adapter is not first_adapter
    assert rebuilt_adapter.connection_state.value == "CONNECTED"
    assert rebuilt_adapter._pending_polls == 3
