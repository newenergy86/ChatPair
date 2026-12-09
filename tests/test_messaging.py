import sqlite3
import pytest

from chatpair.adapters.mock import MockAdapter, MockReply
from chatpair.models.message import MessageType, QueueState
from chatpair.router import DeliveryUnknownError, MessageRouter
from chatpair.service import create_participant, create_project, create_run


def setup_pair(tmp_path):
    db = tmp_path / "chatpair.sqlite3"
    project = create_project(db, "Messaging")
    a = create_participant(db, project.id, "chat-a", "Engineer", "engineer")
    b = create_participant(db, project.id, "chat-b", "Customer", "customer")
    run = create_run(db, project.id)
    return db, project, a, b, run, MessageRouter(db)


def test_message_envelope_persists_and_routes_a_to_b_to_a(tmp_path):
    db, project, a, b, run, router = setup_pair(tmp_path)
    correlation = "workflow-001"

    first = router.enqueue(
        project_id=project.id, run_id=run.id, conversation_id="conversation-a-b",
        sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
        content="Review the requirement.", correlation_id=correlation,
        idempotency_key="task-001", metadata={"stage": "analysis"},
    )
    assert first.queue_state == QueueState.QUEUED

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
    assert adapter_a.received[0].correlation_id == correlation
    assert adapter_a.received[0].metadata["in_reply_to"] == first.envelope.message_id

    messages = router.list_for_run(project.id, run.id)
    assert len(messages) == 2
    assert [item.queue_state for item in messages] == [QueueState.DELIVERED, QueueState.DELIVERED]


def test_idempotency_returns_existing_message_without_duplicate_queue_item(tmp_path):
    db, project, a, b, run, router = setup_pair(tmp_path)
    args = dict(project_id=project.id, run_id=run.id, conversation_id="c",
                sender_id=a.id, recipient_id=b.id, message_type=MessageType.QUESTION,
                content="What is the requirement?", correlation_id="corr",
                idempotency_key="same-key")
    first = router.enqueue(**args)
    duplicate = router.enqueue(**args)
    assert duplicate.envelope.message_id == first.envelope.message_id
    assert len(router.list_for_run(project.id, run.id)) == 1


def test_router_rejects_participant_from_another_project(tmp_path):
    db, project, a, b, run, router = setup_pair(tmp_path)
    other_project = create_project(db, "Other")
    outsider = create_participant(db, other_project.id, "outsider", "Outsider", "customer")
    with pytest.raises(ValueError, match="enabled participants"):
        router.enqueue(project_id=project.id, run_id=run.id, conversation_id="c",
            sender_id=a.id, recipient_id=outsider.id, message_type=MessageType.TASK,
            content="No", correlation_id="corr", idempotency_key="cross-project")


def test_router_rejects_run_from_another_project(tmp_path):
    db, project, a, b, run, router = setup_pair(tmp_path)
    other_project = create_project(db, "Other")
    other_run = create_run(db, other_project.id)
    with pytest.raises(ValueError, match="run does not belong"):
        router.enqueue(project_id=project.id, run_id=other_run.id, conversation_id="c",
            sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
            content="No", correlation_id="corr", idempotency_key="wrong-run")


def test_delivery_unknown_is_not_automatically_retried(tmp_path):
    db, project, a, b, run, router = setup_pair(tmp_path)
    queued = router.enqueue(project_id=project.id, run_id=run.id, conversation_id="c",
        sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
        content="Send once", correlation_id="corr", idempotency_key="unknown")

    class AmbiguousAdapter:
        def __init__(self):
            self.calls = 0
        def send_message(self, message):
            self.calls += 1
            raise DeliveryUnknownError("submission outcome cannot be confirmed")

    adapter = AmbiguousAdapter()
    result = router.dispatch_next({b.id: adapter})
    assert result.queue_state == QueueState.DELIVERY_UNKNOWN
    assert adapter.calls == 1
    assert router.dispatch_next({b.id: adapter}) is None
    assert adapter.calls == 1


def test_fifo_order_and_empty_queue(tmp_path):
    db, project, a, b, run, router = setup_pair(tmp_path)
    first = router.enqueue(project_id=project.id, run_id=run.id, conversation_id="c",
        sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
        content="first", correlation_id="1", idempotency_key="fifo-1")
    second = router.enqueue(project_id=project.id, run_id=run.id, conversation_id="c",
        sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
        content="second", correlation_id="2", idempotency_key="fifo-2")
    adapter = MockAdapter()
    router.dispatch_next({b.id: adapter})
    router.dispatch_next({b.id: adapter})
    assert [m.content for m in adapter.received] == ["first", "second"]
    assert router.dispatch_next({b.id: adapter}) is None


def test_message_schema_rejects_unknown_message_type(tmp_path):
    db, project, a, b, run, router = setup_pair(tmp_path)
    with sqlite3.connect(db) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("""INSERT INTO messages
                (id,project_id,run_id,conversation_id,sender_id,recipient_id,message_type,
                 content,correlation_id,idempotency_key,metadata_json,created_at)
                 VALUES ('bad',?,?,?,?,?,'UNRECOGNIZED','x','c','bad','{}','2026-01-01T00:00:00Z')""",
                (project.id,run.id,"c",a.id,b.id))

