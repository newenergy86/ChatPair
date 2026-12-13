"""Bounded handoff accounting and run deadline enforcement."""
from datetime import datetime, timedelta
import json
import sqlite3
from uuid import uuid4

from chatpair.models.message import QueueState
from chatpair.services.state import TERMINAL, StateManager, utc_now


class TurnLimitExceeded(RuntimeError):
    pass


class TurnCycleDetected(RuntimeError):
    pass


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class TurnController:
    def __init__(self, connection: sqlite3.Connection, clock=utc_now):
        self.connection = connection
        self.clock = clock
        self.states = StateManager(connection, clock)

    def begin_handoff(self, run_id: str, *, reason: str = "Message handoff",
                      message_id: str | None = None, sender_id: str | None = None,
                      recipient_id: str | None = None, correlation_id: str | None = None,
                      sender_type: str = "participant") -> int:
        """Reserve a handoff, detect repeated directed edges within one correlation, and start its deadline."""
        identity = (message_id, recipient_id, correlation_id)
        if any(value is not None for value in identity) and not all(
            isinstance(value, str) and value.strip() for value in identity
        ):
            raise ValueError("message_id, recipient_id and correlation_id must be supplied together")
        if sender_type not in {"participant", "human_owner", "system"}:
            raise ValueError("sender_type must be participant, human_owner or system")
        if message_id is not None and sender_type == "participant" and (not isinstance(sender_id, str) or not sender_id.strip()):
            raise ValueError("participant handoffs require sender_id")
        if sender_type in {"human_owner", "system"} and sender_id is not None:
            raise ValueError("owner and system handoffs must not use a participant sender_id")
        now = self.clock()
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            run = self.connection.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
            if run is None:
                raise ValueError("Run not found")
            if run["status"] != "RUNNING":
                raise ValueError(f"Cannot hand off while run is {run['status']}")
            if message_id is not None:
                repeated = self.connection.execute(
                    """SELECT 1 FROM run_handoffs WHERE run_id=? AND correlation_id=?
                       AND sender_type=? AND sender_id IS ? AND recipient_id=?""",
                    (run_id, correlation_id, sender_type, sender_id, recipient_id),
                ).fetchone()
                if repeated is not None:
                    self._transition_locked(run, "PAUSED", "Repeated directed handoff detected within the same correlation", now)
                    self._event(run, "HANDOFF_CYCLE_DETECTED", "RUNNING", "PAUSED",
                                "Repeated directed handoff detected within the same correlation", now,
                                {"correlation_id": correlation_id, "sender_id": sender_id,
                                 "recipient_id": recipient_id, "message_id": message_id})
                    self.connection.commit()
                    raise TurnCycleDetected("Repeated directed handoff detected within the same correlation")
            if run["started_at"] and (_parse(now) - _parse(run["started_at"])).total_seconds() >= run["max_duration_seconds"]:
                self._transition_locked(run, "FAILED", "Maximum run duration exceeded", now)
                self.connection.commit()
                raise TurnLimitExceeded("Maximum run duration exceeded")
            if run["handoff_count"] >= run["max_handoffs"]:
                self._transition_locked(run, "PAUSED", "Maximum handoff count reached", now)
                self.connection.commit()
                raise TurnLimitExceeded("Maximum handoff count reached")
            if message_id is not None:
                queued = self.connection.execute(
                    """UPDATE message_queue SET state='SENDING',updated_at=?,error=NULL
                       WHERE message_id=? AND state='QUEUED'""",
                    (now, message_id),
                )
                if queued.rowcount != 1:
                    raise ValueError("Message is not in QUEUED state")
            count = run["handoff_count"] + 1
            self.connection.execute(
                """UPDATE runs SET handoff_count=?,response_started_at=?,last_handoff_at=?,updated_at=?
                   WHERE id=? AND status='RUNNING' AND handoff_count=?""",
                (count, now, now, now, run_id, run["handoff_count"]),
            )
            if message_id is not None:
                self.connection.execute(
                    """INSERT INTO run_handoffs(id,project_id,run_id,message_id,sender_type,sender_id,
                       recipient_id,correlation_id,created_at) VALUES(?,?,?,?,?,?,?,?,?)""",
                    (str(uuid4()), run["project_id"], run_id, message_id, sender_type, sender_id,
                     recipient_id, correlation_id, now),
                )
            self._event(run, "HANDOFF_STARTED", "RUNNING", "RUNNING", reason, now,
                        {"handoff_count": count, "max_handoffs": run["max_handoffs"],
                         "message_id": message_id, "correlation_id": correlation_id})
            self.connection.commit()
            return count
        except Exception:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise

    def complete_response(self, run_id: str, *, reason: str = "Response completed") -> None:
        now = self.clock()
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            run = self.connection.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
            if run is None:
                raise ValueError("Run not found")
            if run["status"] != "RUNNING":
                raise ValueError(f"Cannot complete a response while run is {run['status']}")
            if run["response_started_at"] is None:
                raise ValueError("No response is currently awaited")
            self.connection.execute("UPDATE runs SET response_started_at=NULL,updated_at=? WHERE id=? AND status='RUNNING'",
                                    (now, run_id))
            self._event(run, "RESPONSE_COMPLETED", "RUNNING", "RUNNING", reason, now, {})
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise


    def finish_handoff(self, run_id: str, message_id: str, *, queue_state: QueueState,
                       error: str | None = None, response_complete: bool = False,
                       response_wait_interval_seconds: float | None = None) -> None:
        """Commit delivery outcome, response timer and any safety pause atomically."""
        if queue_state not in {QueueState.DELIVERED, QueueState.FAILED, QueueState.DELIVERY_UNKNOWN}:
            raise ValueError("A handoff must finish as DELIVERED, FAILED or DELIVERY_UNKNOWN")
        if not isinstance(response_complete, bool):
            raise ValueError("response_complete must be boolean")
        if response_wait_interval_seconds is not None and (
            isinstance(response_wait_interval_seconds, bool)
            or not isinstance(response_wait_interval_seconds, (int, float))
            or response_wait_interval_seconds <= 0
        ):
            raise ValueError("response_wait_interval_seconds must be positive")
        if response_wait_interval_seconds is not None and (
            queue_state != QueueState.DELIVERED or response_complete
        ):
            raise ValueError("a response wait requires delivered, incomplete response state")
        if queue_state != QueueState.DELIVERED and not error:
            raise ValueError("Failed or unknown delivery requires an error reason")
        now = self.clock()
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            updated = self.connection.execute(
                """UPDATE message_queue SET state=?,updated_at=?,error=?
                   WHERE message_id=? AND state='SENDING'""",
                (queue_state.value, now, error, message_id),
            )
            if updated.rowcount != 1:
                raise ValueError("Message is not in SENDING state")
            run = self.connection.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
            if run is None:
                raise ValueError("Run not found")
            if queue_state == QueueState.DELIVERED:
                if response_wait_interval_seconds is not None:
                    message = self.connection.execute(
                        "SELECT project_id,idempotency_key FROM messages WHERE id=?", (message_id,)
                    ).fetchone()
                    if message is None or run["response_started_at"] is None:
                        raise ValueError("cannot persist response wait without message identity and active deadline")
                    deadline = (_parse(run["response_started_at"]) +
                                timedelta(seconds=run["response_timeout_seconds"])).isoformat(
                                    timespec="microseconds").replace("+00:00", "Z")
                    self.connection.execute(
                        """INSERT INTO response_waits
                           (id,project_id,run_id,message_id,idempotency_key,state,poll_interval_seconds,
                            poll_count,started_at,next_poll_at,deadline_at,created_at,updated_at)
                           VALUES(?,?,?,?,?,'WAITING',?,0,?,?,?,?,?)""",
                        (str(uuid4()),message["project_id"],run_id,message_id,message["idempotency_key"],
                         float(response_wait_interval_seconds),run["response_started_at"],now,deadline,now,now),
                    )
                    self._event(run,"RESPONSE_WAIT_STARTED",run["status"],run["status"],
                                "Response observation scheduled",now,
                                {"message_id":message_id,"deadline_at":deadline,
                                 "poll_interval_seconds":float(response_wait_interval_seconds)})
                if response_complete and run["response_started_at"] is not None:
                    self.connection.execute(
                        "UPDATE runs SET response_started_at=NULL,updated_at=? WHERE id=?",
                        (now, run_id),
                    )
                    self._event(run, "RESPONSE_COMPLETED", run["status"], run["status"],
                                "Adapter confirmed response completion", now,
                                {"message_id": message_id})
            else:
                if run["response_started_at"] is not None:
                    self.connection.execute(
                        "UPDATE runs SET response_started_at=NULL,updated_at=? WHERE id=?",
                        (now, run_id),
                    )
                if run["status"] == "RUNNING":
                    self.connection.execute(
                        "UPDATE runs SET status='PAUSED',updated_at=? WHERE id=? AND status='RUNNING'",
                        (now, run_id),
                    )
                    self._event(run, "RUN_STATE_CHANGED", "RUNNING", "PAUSED",
                                "Message delivery requires owner reconciliation", now,
                                {"message_id": message_id, "queue_state": queue_state.value})
                self._event(run, "HANDOFF_FAILED", run["status"],
                            "PAUSED" if run["status"] == "RUNNING" else run["status"],
                            error or "Delivery failed", now,
                            {"message_id": message_id, "queue_state": queue_state.value})
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise

    def check_deadlines(self) -> list[dict]:
        """Apply run-duration and response deadlines; returns affected runs."""
        now = self.clock()
        rows = self.connection.execute(
            "SELECT * FROM runs WHERE status='RUNNING' ORDER BY created_at,id"
        ).fetchall()
        affected = []
        for run in rows:
            elapsed = (_parse(now) - _parse(run["started_at"])).total_seconds() if run["started_at"] else 0
            if elapsed >= run["max_duration_seconds"]:
                affected.append(self.states.transition(run["id"], "FAILED", reason="Maximum run duration exceeded",
                                                       expected_status="RUNNING"))
            elif run["response_started_at"] and (_parse(now) - _parse(run["response_started_at"])).total_seconds() >= run["response_timeout_seconds"]:
                affected.append(self.states.transition(run["id"], "PAUSED", reason="Response timeout exceeded; owner review required",
                                                       expected_status="RUNNING"))
        return affected

    def _transition_locked(self, run, target, reason, now):
        finished = now if target in TERMINAL else run["finished_at"]
        self.connection.execute("UPDATE runs SET status=?,updated_at=?,finished_at=? WHERE id=? AND status='RUNNING'",
                                (target, now, finished, run["id"]))
        self._event(run, "RUN_STATE_CHANGED", run["status"], target, reason, now, {})

    def _event(self, run, event_type, previous, current, reason, now, payload):
        self.connection.execute(
            """INSERT INTO events(id,project_id,run_id,event_type,actor_type,target_type,target_id,
               outcome,reason,payload_json,created_at) VALUES(?,?,?,?,'system','run',?,?,?,?,?)""",
            (str(uuid4()), run["project_id"], run["id"], event_type, run["id"], current, reason,
             json.dumps({"previous_status": previous, "next_status": current, **payload}, sort_keys=True), now),
        )
