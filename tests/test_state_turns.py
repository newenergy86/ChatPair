from datetime import datetime, timedelta, timezone
import sqlite3

import pytest

from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.repositories.participants import ParticipantRepository
from chatpair.repositories.projects import ProjectRepository
from chatpair.repositories.runs import RunRepository
from chatpair.repositories.messages import MessageRepository
from chatpair.models.message import MessageType, QueueState
from chatpair.services.decisions import HumanDecisionQueue
from chatpair.services.state import StateManager
from chatpair.services.turns import TurnController, TurnLimitExceeded


class Clock:
    def __init__(self):
        self.value = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    def __call__(self):
        return self.value.isoformat(timespec="microseconds").replace("+00:00", "Z")
    def advance(self, seconds):
        self.value += timedelta(seconds=seconds)


def setup(tmp_path, *, max_handoffs=3, response_timeout=30, max_duration=300):
    connection = open_database(tmp_path / "state.sqlite3")
    apply_migrations(connection)
    project = ProjectRepository(connection).create("State tests")
    run = RunRepository(connection).create(project.id, max_handoffs, response_timeout, max_duration)
    clock = Clock()
    states = StateManager(connection, clock)
    states.transition(run.id, "INITIALIZING", reason="Initialize")
    states.transition(run.id, "RUNNING", reason="Start")
    return connection, project, run, clock, states


def test_valid_transitions_and_terminal_states(tmp_path):
    connection, project, run, clock, states = setup(tmp_path)
    assert states.get(run.id)["status"] == "RUNNING"
    paused = states.pause(run.id, reason="Operator pause")
    assert paused["status"] == "PAUSED"
    resumed = states.resume(run.id)
    assert resumed["status"] == "RUNNING"
    stopped = states.stop(run.id)
    assert stopped["status"] == "STOPPED"
    with pytest.raises(ValueError, match="Invalid run transition"):
        states.transition(run.id, "RUNNING", reason="Cannot restart terminal run")
    events = connection.execute("SELECT event_type FROM events WHERE run_id=?", (run.id,)).fetchall()
    assert [row[0] for row in events] == ["RUN_STATE_CHANGED"] * 5


def test_human_required_cannot_be_bypassed_by_resume(tmp_path):
    connection, project, run, clock, states = setup(tmp_path)
    participant = ParticipantRepository(connection).create(project.id, "engineer", "Engineer", "engineer")
    HumanDecisionQueue(connection).submit(
        project_id=project.id, run_id=run.id, requester_id=participant.id,
        action_key="scope.change", scope_key="phase-1", reason="Need approval",
        context={}, idempotency_key="decision-1")
    with pytest.raises(ValueError, match="Invalid run transition"):
        states.resume(run.id)
    assert states.get(run.id)["status"] == "HUMAN_REQUIRED"
    stopped = states.stop(run.id, reason="Owner stopped gated run")
    assert stopped["status"] == "STOPPED"


def test_state_and_event_are_transactional(tmp_path):
    connection, project, run, clock, states = setup(tmp_path)
    connection.execute("CREATE TRIGGER reject_state_event BEFORE INSERT ON events WHEN NEW.event_type='RUN_STATE_CHANGED' BEGIN SELECT RAISE(ABORT,'audit unavailable'); END")
    connection.commit()
    with pytest.raises(sqlite3.IntegrityError, match="audit unavailable"):
        states.pause(run.id, reason="Must rollback")
    assert states.get(run.id)["status"] == "RUNNING"


def test_handoff_counter_and_response_completion(tmp_path):
    connection, project, run, clock, states = setup(tmp_path, max_handoffs=2)
    turns = TurnController(connection, clock)
    assert turns.begin_handoff(run.id) == 1
    row = states.get(run.id)
    assert row["handoff_count"] == 1
    assert row["response_started_at"] == clock()
    turns.complete_response(run.id)
    assert states.get(run.id)["response_started_at"] is None
    assert turns.begin_handoff(run.id) == 2
    turns.complete_response(run.id)
    with pytest.raises(TurnLimitExceeded, match="Maximum handoff count"):
        turns.begin_handoff(run.id)
    assert states.get(run.id)["status"] == "PAUSED"


def test_response_timeout_pauses_run(tmp_path):
    connection, project, run, clock, states = setup(tmp_path, response_timeout=10)
    turns = TurnController(connection, clock)
    turns.begin_handoff(run.id)
    clock.advance(10)
    affected = turns.check_deadlines()
    assert len(affected) == 1
    assert affected[0]["status"] == "PAUSED"
    assert affected[0]["response_started_at"] is not None


def test_max_run_duration_fails_run(tmp_path):
    connection, project, run, clock, states = setup(tmp_path, max_duration=20)
    turns = TurnController(connection, clock)
    clock.advance(20)
    affected = turns.check_deadlines()
    assert len(affected) == 1
    assert affected[0]["status"] == "FAILED"
    assert affected[0]["finished_at"] == clock()


def test_recovery_marks_sending_unknown_and_pauses_active_run(tmp_path):
    connection, project, run, clock, states = setup(tmp_path)
    a = ParticipantRepository(connection).create(project.id, "a", "A", "engineer")
    b = ParticipantRepository(connection).create(project.id, "b", "B", "customer")
    queued = MessageRepository(connection).enqueue(
        project_id=project.id, run_id=run.id, conversation_id="conv", sender_id=a.id,
        recipient_id=b.id, message_type=MessageType.TASK, content="Task", correlation_id="corr",
        idempotency_key="recovery-1")
    MessageRepository(connection).set_state(queued.envelope.message_id, QueueState.SENDING)
    result = states.recover()
    assert result["paused_runs"] == [run.id]
    assert result["unknown_messages"] == [queued.envelope.message_id]
    assert states.get(run.id)["status"] == "PAUSED"
    message = MessageRepository(connection).get(queued.envelope.message_id)
    assert message.queue_state == QueueState.DELIVERY_UNKNOWN
    assert states.recover() == {"paused_runs": [], "unknown_messages": []}


def test_recovery_preserves_human_required_gate(tmp_path):
    connection, project, run, clock, states = setup(tmp_path)
    participant = ParticipantRepository(connection).create(project.id, "engineer", "Engineer", "engineer")
    HumanDecisionQueue(connection).submit(
        project_id=project.id, run_id=run.id, requester_id=participant.id,
        action_key="scope.change", scope_key="phase-1", reason="Need approval",
        context={}, idempotency_key="decision-2")
    result = states.recover()
    assert result["paused_runs"] == []
    assert states.get(run.id)["status"] == "HUMAN_REQUIRED"


def test_handoff_reservation_atomically_marks_message_sending_for_recovery(tmp_path):
    connection, project, run, clock, states = setup(tmp_path)
    a = ParticipantRepository(connection).create(project.id, "a", "A", "engineer")
    b = ParticipantRepository(connection).create(project.id, "b", "B", "customer")
    queued = MessageRepository(connection).enqueue(
        project_id=project.id, run_id=run.id, conversation_id="conv", sender_id=a.id,
        recipient_id=b.id, message_type=MessageType.TASK, content="Task", correlation_id="corr-atomic",
        idempotency_key="atomic-reserve")
    turns = TurnController(connection, clock)
    turns.begin_handoff(run.id, message_id=queued.envelope.message_id,
                        sender_id=a.id, recipient_id=b.id, correlation_id="corr-atomic")
    assert MessageRepository(connection).get(queued.envelope.message_id).queue_state == QueueState.SENDING
    recovered = states.recover()
    assert recovered["unknown_messages"] == [queued.envelope.message_id]
    assert MessageRepository(connection).get(queued.envelope.message_id).queue_state == QueueState.DELIVERY_UNKNOWN


def test_recovery_pauses_initializing_run_without_duplicate_events(tmp_path):
    connection = open_database(tmp_path / "initializing-recovery.sqlite3")
    apply_migrations(connection)
    project = ProjectRepository(connection).create("Initializing recovery")
    run = RunRepository(connection).create(project.id)
    states = StateManager(connection)
    states.transition(run.id, "INITIALIZING", reason="Initialize")
    before = connection.execute(
        "SELECT COUNT(*) FROM events WHERE run_id=?", (run.id,)
    ).fetchone()[0]

    result = states.recover()

    assert result == {"paused_runs": [run.id], "unknown_messages": []}
    assert states.get(run.id)["status"] == "PAUSED"
    assert states.recover() == {"paused_runs": [], "unknown_messages": []}
    after = connection.execute(
        "SELECT COUNT(*) FROM events WHERE run_id=?", (run.id,)
    ).fetchone()[0]
    assert after == before + 1
    connection.close()
