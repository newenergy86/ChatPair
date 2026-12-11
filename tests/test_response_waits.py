from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import threading

import pytest

from chatpair.adapters.mock import MockAdapter, MockFault, MockReply
from chatpair.adapters.protocol import AdapterResponse, AdapterResponseState
from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.models.message import MessageType, QueueState
from chatpair.repositories.messages import MessageRepository
from chatpair.repositories.participants import ParticipantRepository
from chatpair.repositories.projects import ProjectRepository
from chatpair.repositories.runs import RunRepository
from chatpair.router import MessageRouter
from chatpair.services.response_waits import ResponseWaitManager
from chatpair.services.state import StateManager
from chatpair.services.turns import TurnController


class Clock:
    def __init__(self):
        self.value = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value.isoformat(timespec="microseconds").replace("+00:00", "Z")

    def advance(self, seconds):
        self.value += timedelta(seconds=seconds)


def prepare_wait(tmp_path, *, timeout=10, pending_polls=1):
    db = tmp_path / "response-waits.sqlite3"
    clock = Clock()
    connection = open_database(db)
    apply_migrations(connection)
    project = ProjectRepository(connection).create("Response waits")
    a = ParticipantRepository(connection).create(project.id, "a", "A", "engineer")
    b = ParticipantRepository(connection).create(project.id, "b", "B", "customer")
    run = RunRepository(connection).create(project.id, max_handoffs=5,
                                           response_timeout_seconds=timeout)
    states = StateManager(connection, clock)
    states.transition(run.id, "INITIALIZING", reason="Test setup")
    states.transition(run.id, "RUNNING", reason="Test setup")
    queued = MessageRepository(connection).enqueue(
        project_id=project.id, run_id=run.id, conversation_id="conversation",
        sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
        content="Do the task", correlation_id="response-wait-test",
        idempotency_key="response-wait-key",
    )
    turns = TurnController(connection, clock)
    turns.begin_handoff(run.id, message_id=queued.envelope.message_id,
                        sender_id=a.id, recipient_id=b.id,
                        correlation_id=queued.envelope.correlation_id)
    adapter = MockAdapter(fault=MockFault.PENDING_RESPONSE, pending_polls=pending_polls,
                          reply=MockReply(MessageType.ANSWER, "Completed answer"))
    adapter.send_message(queued.envelope, queued.idempotency_key)
    turns.finish_handoff(run.id, queued.envelope.message_id,
                         queue_state=QueueState.DELIVERED, response_complete=False)
    connection.close()
    manager = ResponseWaitManager(db, clock)
    wait = manager.start(queued.envelope.message_id, queued.idempotency_key,
                         poll_interval_seconds=1)
    return db, project, a, b, run, queued, clock, states, adapter, manager, wait


def get_run(db, run_id, clock):
    with open_database(db) as connection:
        return StateManager(connection, clock).get(run_id)


def test_response_wait_polls_only_when_due_and_forwards_reply_once(tmp_path):
    db, project, a, b, run, queued, clock, states, adapter, manager, wait = prepare_wait(tmp_path)
    assert wait["state"] == "WAITING"
    assert manager.poll_once(queued.envelope.message_id, adapter)["poll_count"] == 1
    # The next poll is not due yet; no extra adapter snapshot is requested.
    assert manager.poll_once(queued.envelope.message_id, adapter)["poll_count"] == 1
    clock.advance(1)
    completed = manager.poll_once(queued.envelope.message_id, adapter)
    assert completed["state"] == "COMPLETE"
    assert completed["poll_count"] == 2
    assert completed["reply_content"] == "Completed answer"
    assert get_run(db, run.id, clock)["response_started_at"] is None
    with open_database(db) as connection:
        replies = connection.execute(
            "SELECT COUNT(*) FROM messages WHERE run_id=? AND idempotency_key=?",
            (run.id, f"reply:{queued.envelope.message_id}"),
        ).fetchone()[0]
    assert replies == 1
    assert manager.poll_once(queued.envelope.message_id, adapter)["state"] == "COMPLETE"
    assert adapter.calls == 1


def test_response_wait_timeout_pauses_run_without_resubmitting(tmp_path):
    db, project, a, b, run, queued, clock, states, adapter, manager, wait = prepare_wait(
        tmp_path, timeout=2, pending_polls=100
    )
    clock.advance(2)
    result = manager.poll_once(queued.envelope.message_id, adapter)
    assert result["state"] == "TIMED_OUT"
    assert get_run(db, run.id, clock)["status"] == "PAUSED"
    assert get_run(db, run.id, clock)["response_started_at"] is None
    assert adapter.calls == 1


def test_response_wait_can_be_cancelled_and_requires_owner_resume(tmp_path):
    db, project, a, b, run, queued, clock, states, adapter, manager, wait = prepare_wait(tmp_path)
    cancelled = manager.cancel(queued.envelope.message_id, reason="Owner cancelled observation")
    assert cancelled["state"] == "CANCELLED"
    assert get_run(db, run.id, clock)["status"] == "PAUSED"
    assert get_run(db, run.id, clock)["response_started_at"] is None
    assert manager.poll_once(queued.envelope.message_id, adapter)["state"] == "CANCELLED"
    assert adapter.calls == 1


def test_response_wait_survives_restart_and_resumes_only_after_owner_resume(tmp_path):
    db, project, a, b, run, queued, clock, states, adapter, manager, wait = prepare_wait(tmp_path)
    with open_database(db) as connection:
        recovered = StateManager(connection, clock).recover()
    assert recovered["paused_runs"] == [run.id]
    assert manager.get(queued.envelope.message_id)["state"] == "WAITING"
    assert manager.poll_once(queued.envelope.message_id, adapter)["poll_count"] == 0
    assert adapter.calls == 1

    with open_database(db) as connection:
        StateManager(connection, clock).resume(run.id, reason="Owner resumes after restart")
    assert manager.poll_once(queued.envelope.message_id, adapter)["poll_count"] == 1
    assert adapter.calls == 1



def test_wait_creation_is_idempotent_and_due_list_is_bounded(tmp_path):
    db, project, a, b, run, queued, clock, states, adapter, manager, wait = prepare_wait(tmp_path)
    repeated = manager.start(queued.envelope.message_id, queued.idempotency_key,
                             poll_interval_seconds=3)
    assert repeated["id"] == wait["id"]
    assert [item["message_id"] for item in manager.list_due(limit=10)] == [
        queued.envelope.message_id
    ]
    with pytest.raises(ValueError, match="limit"):
        manager.list_due(limit=0)


def test_router_dispatch_persists_wait_for_async_observer(tmp_path):
    db = tmp_path / "router-response-wait.sqlite3"
    from chatpair.service import create_participant, create_project, create_run

    project = create_project(db, "Router async response")
    a = create_participant(db, project.id, "a", "A", "engineer")
    b = create_participant(db, project.id, "b", "B", "customer")
    run = create_run(db, project.id)
    with open_database(db) as connection:
        apply_migrations(connection)
        StateManager(connection).transition(run.id, "INITIALIZING", reason="Setup")
        StateManager(connection).transition(run.id, "RUNNING", reason="Setup")
    router = MessageRouter(db)
    queued = router.enqueue(
        project_id=project.id, run_id=run.id, conversation_id="router-async",
        sender_id=a.id, recipient_id=b.id, message_type=MessageType.TASK,
        content="Async task", correlation_id="router-async", idempotency_key="router-async",
    )
    adapter = MockAdapter(fault=MockFault.PENDING_RESPONSE, pending_polls=1,
                          reply=MockReply(MessageType.ANSWER, "Async reply"))
    sent = router.dispatch_next({b.id: adapter})
    assert sent.queue_state == QueueState.DELIVERED
    wait = ResponseWaitManager(db).get(queued.envelope.message_id)
    assert wait["state"] == "WAITING"
    assert wait["idempotency_key"] == queued.idempotency_key
    # The explicit scheduler API performs one snapshot and does not send again.
    polled = router.poll_response_wait(queued.envelope.message_id, {b.id: adapter})
    assert polled["state"] == "WAITING"
    assert adapter.calls == 1

def test_response_completion_and_reply_enqueue_roll_back_together(tmp_path):
    db, project, a, b, run, queued, clock, states, adapter, manager, wait = prepare_wait(
        tmp_path, pending_polls=0
    )
    with open_database(db) as connection:
        connection.execute(
            """CREATE TRIGGER reject_reply_queue_insert
               BEFORE INSERT ON message_queue
               WHEN (SELECT idempotency_key FROM messages WHERE id=NEW.message_id) LIKE 'reply:%'
               BEGIN SELECT RAISE(ABORT, 'simulated reply queue failure'); END"""
        )

    with pytest.raises(Exception, match="simulated reply queue failure"):
        manager.poll_once(queued.envelope.message_id, adapter)

    persisted = manager.get(queued.envelope.message_id)
    assert persisted["state"] == "WAITING"
    assert persisted["reply_content"] is None
    current_run = get_run(db, run.id, clock)
    assert current_run["status"] == "RUNNING"
    assert current_run["response_started_at"] is not None
    with open_database(db) as connection:
        reply_count = connection.execute(
            "SELECT COUNT(*) FROM messages WHERE run_id=? AND idempotency_key=?",
            (run.id, f"reply:{queued.envelope.message_id}"),
        ).fetchone()[0]
        completed_events = connection.execute(
            "SELECT COUNT(*) FROM events WHERE run_id=? AND event_type='RESPONSE_COMPLETED'",
            (run.id,),
        ).fetchone()[0]
    assert reply_count == 0
    assert completed_events == 0


def test_concurrent_pollers_only_one_observes_adapter_response(tmp_path):
    db, project, a, b, run, queued, clock, states, adapter, manager, wait = prepare_wait(tmp_path)
    entered = threading.Event()
    release = threading.Event()

    class BlockingObserver:
        def __init__(self):
            self.calls = 0

        def get_response(self, message, idempotency_key):
            self.calls += 1
            entered.set()
            assert release.wait(timeout=2)
            return AdapterResponse(AdapterResponseState.PENDING)

    observer = BlockingObserver()
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(manager.poll_once, queued.envelope.message_id, observer)
        assert entered.wait(timeout=2)
        second = pool.submit(manager.poll_once, queued.envelope.message_id, observer)
        second_result = second.result(timeout=2)
        assert second_result["poll_claim_token"] is not None
        assert observer.calls == 1
        release.set()
        first_result = first.result(timeout=2)

    assert first_result["poll_count"] == 1
    assert first_result["poll_claim_token"] is None
    assert first_result["poll_claimed_at"] is None
    assert observer.calls == 1
    with open_database(db) as connection:
        events = connection.execute(
            "SELECT COUNT(*) FROM events WHERE run_id=? AND event_type='RESPONSE_POLL_PENDING'",
            (run.id,),
        ).fetchone()[0]
    assert events == 1


def test_restart_recovery_clears_response_poll_claims(tmp_path):
    db, project, a, b, run, queued, clock, states, adapter, manager, wait = prepare_wait(tmp_path)
    with open_database(db) as connection:
        connection.execute(
            "UPDATE response_waits SET poll_claim_token='stale-claim',poll_claimed_at=? WHERE message_id=?",
            (clock(),queued.envelope.message_id),
        )
        connection.commit()
        recovered = StateManager(connection, clock).recover()
        assert recovered["paused_runs"] == [run.id]
        claimed = connection.execute(
            "SELECT poll_claim_token,poll_claimed_at FROM response_waits WHERE message_id=?",
            (queued.envelope.message_id,),
        ).fetchone()
        assert claimed["poll_claim_token"] is None
        assert claimed["poll_claimed_at"] is None
    assert manager.get(queued.envelope.message_id)["state"] == "WAITING"
    assert get_run(db, run.id, clock)["status"] == "PAUSED"


def test_cancelled_wait_ignores_late_observer_completion(tmp_path):
    db, project, a, b, run, queued, clock, states, adapter, manager, wait = prepare_wait(tmp_path)
    entered = threading.Event()
    release = threading.Event()

    class BlockingCompleteObserver:
        def __init__(self):
            self.calls = 0

        def get_response(self, message, idempotency_key):
            self.calls += 1
            entered.set()
            assert release.wait(timeout=2)
            from chatpair.adapters.protocol import AdapterReply
            return AdapterResponse(
                AdapterResponseState.COMPLETE,
                AdapterReply(MessageType.ANSWER, "Late answer"),
            )

    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(manager.poll_once, queued.envelope.message_id, BlockingCompleteObserver())
        assert entered.wait(timeout=2)
        cancelled = manager.cancel(queued.envelope.message_id, reason="Owner cancelled during observation")
        assert cancelled["state"] == "CANCELLED"
        release.set()
        result = pending.result(timeout=2)

    assert result["state"] == "CANCELLED"
    assert result["reply_content"] is None
    assert result["poll_claim_token"] is None
    with open_database(db) as connection:
        replies = connection.execute(
            "SELECT COUNT(*) FROM messages WHERE run_id=? AND idempotency_key=?",
            (run.id,f"reply:{queued.envelope.message_id}"),
        ).fetchone()[0]
    assert replies == 0


def test_observer_exception_releases_claim_and_pauses_run(tmp_path):
    db, project, a, b, run, queued, clock, states, adapter, manager, wait = prepare_wait(tmp_path)

    class BrokenObserver:
        def get_response(self, message, idempotency_key):
            raise RuntimeError("observer unavailable")

    result = manager.poll_once(queued.envelope.message_id, BrokenObserver())
    assert result["state"] == "UNKNOWN"
    assert result["poll_claim_token"] is None
    assert result["poll_claimed_at"] is None
    assert get_run(db, run.id, clock)["status"] == "PAUSED"

def test_response_deadline_wins_over_in_flight_observer_completion(tmp_path):
    db, project, a, b, run, queued, clock, states, adapter, manager, wait = prepare_wait(
        tmp_path, timeout=2, pending_polls=100
    )
    entered = threading.Event()
    release = threading.Event()

    class BlockingCompleteObserver:
        def __init__(self):
            self.calls = 0

        def get_response(self, message, idempotency_key):
            self.calls += 1
            entered.set()
            assert release.wait(timeout=2)
            from chatpair.adapters.protocol import AdapterReply
            return AdapterResponse(
                AdapterResponseState.COMPLETE,
                AdapterReply(MessageType.ANSWER, "Late answer after deadline"),
            )

    observer = BlockingCompleteObserver()
    with ThreadPoolExecutor(max_workers=2) as pool:
        in_flight = pool.submit(manager.poll_once, queued.envelope.message_id, observer)
        assert entered.wait(timeout=2)

        # Advance the deterministic clock to the deadline while the first observer is blocked.
        clock.advance(2)
        timed_out = pool.submit(manager.poll_once, queued.envelope.message_id, observer).result(timeout=2)
        assert timed_out["state"] == "TIMED_OUT"

        release.set()
        late_result = in_flight.result(timeout=2)

    assert late_result["state"] == "TIMED_OUT"
    assert observer.calls == 1
    assert late_result["reply_content"] is None
    assert late_result["poll_claim_token"] is None
    assert late_result["poll_claimed_at"] is None
    assert get_run(db, run.id, clock)["status"] == "PAUSED"
    assert get_run(db, run.id, clock)["response_started_at"] is None
    with open_database(db) as connection:
        replies = connection.execute(
            "SELECT COUNT(*) FROM messages WHERE run_id=? AND idempotency_key=?",
            (run.id, f"reply:{queued.envelope.message_id}"),
        ).fetchone()[0]
        timeout_events = connection.execute(
            "SELECT COUNT(*) FROM events WHERE run_id=? AND event_type='RESPONSE_TIMED_OUT'",
            (run.id,),
        ).fetchone()[0]
    assert replies == 0
    assert timeout_events == 1
