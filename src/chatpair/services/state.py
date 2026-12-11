"""Run state machine with transactional state and audit persistence."""
from datetime import datetime, timezone
import json
import sqlite3
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


TRANSITIONS = {
    "CREATED": {"INITIALIZING", "FAILED", "STOPPED"},
    "INITIALIZING": {"RUNNING", "PAUSED", "FAILED", "STOPPED"},
    "RUNNING": {"PAUSED", "HUMAN_REQUIRED", "COMPLETED", "FAILED", "STOPPED"},
    "PAUSED": {"RUNNING", "HUMAN_REQUIRED", "FAILED", "STOPPED"},
    # HUMAN_REQUIRED is intentionally absent: only HumanDecisionQueue may release this gate.
    "HUMAN_REQUIRED": {"STOPPED"},
    "COMPLETED": set(), "FAILED": set(), "STOPPED": set(),
}
TERMINAL = {"COMPLETED", "FAILED", "STOPPED"}


class StateManager:
    def __init__(self, connection: sqlite3.Connection, clock=utc_now):
        self.connection = connection
        self.clock = clock

    def get(self, run_id: str):
        row = self.connection.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        return dict(row) if row else None

    def transition(self, run_id: str, to_status: str, *, reason: str,
                   actor_type: str = "system", actor_id: str | None = None,
                   expected_status: str | None = None) -> dict:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("A transition reason is required")
        if to_status not in TRANSITIONS:
            raise ValueError(f"Unknown run status: {to_status}")
        now = self.clock()
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            row = self.connection.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
            if row is None:
                raise ValueError("Run not found")
            current = row["status"]
            if to_status not in TRANSITIONS[current]:
                raise ValueError(f"Invalid run transition: {current} -> {to_status}")
            if expected_status is not None and current != expected_status:
                raise ValueError(f"Run state changed: expected {expected_status}, found {current}")
            started_at = row["started_at"] or (now if to_status == "RUNNING" else None)
            finished_at = now if to_status in TERMINAL else row["finished_at"]
            updated = self.connection.execute(
                """UPDATE runs SET status=?,updated_at=?,started_at=?,finished_at=?
                   WHERE id=? AND status=?""",
                (to_status, now, started_at, finished_at, run_id, current),
            )
            if updated.rowcount != 1:
                raise ValueError("Run state changed concurrently")
            self._event(row["project_id"], run_id, "RUN_STATE_CHANGED", current, to_status,
                        reason, actor_type, actor_id, now)
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise
        result = self.get(run_id)
        assert result is not None
        return result

    def pause(self, run_id: str, *, reason: str, actor_type="human_owner", actor_id=None):
        return self.transition(run_id, "PAUSED", reason=reason, actor_type=actor_type, actor_id=actor_id)

    def resume(self, run_id: str, *, reason: str = "Owner resumed the run", actor_id=None):
        return self.transition(run_id, "RUNNING", reason=reason, actor_type="human_owner", actor_id=actor_id,
                               expected_status="PAUSED")

    def stop(self, run_id: str, *, reason: str = "Owner stopped the run", actor_id=None):
        return self.transition(run_id, "STOPPED", reason=reason, actor_type="human_owner", actor_id=actor_id)

    def _event(self, project_id, run_id, event_type, previous, current, reason,
               actor_type, actor_id, now, payload=None):
        self.connection.execute(
            """INSERT INTO events(id,project_id,run_id,event_type,actor_type,actor_id,
               target_type,target_id,outcome,reason,payload_json,created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid4()), project_id, run_id, event_type, actor_type, actor_id,
             "run", run_id, current, reason,
             json.dumps({"previous_status": previous, "next_status": current, **(payload or {})}, sort_keys=True), now),
        )

    def recover(self) -> dict:
        """Fail closed after process restart; never replay an in-flight send."""
        now = self.clock()
        recovered = {"paused_runs": [], "unknown_messages": []}
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            sending = self.connection.execute(
                """SELECT m.id,m.project_id,m.run_id FROM message_queue q
                   JOIN messages m ON m.id=q.message_id WHERE q.state='SENDING'"""
            ).fetchall()
            for msg in sending:
                self.connection.execute(
                    "UPDATE message_queue SET state='DELIVERY_UNKNOWN',updated_at=?,error=? WHERE message_id=? AND state='SENDING'",
                    (now, "Process restarted while delivery was in flight; outcome requires reconciliation", msg["id"]),
                )
                recovered["unknown_messages"].append(msg["id"])
            active = self.connection.execute(
                "SELECT * FROM runs WHERE status IN ('INITIALIZING','RUNNING') ORDER BY created_at,id"
            ).fetchall()
            # A process restart invalidates in-flight response-observation claims.
            # Runs are paused below, so these waits cannot be polled until owner resume.
            self.connection.execute(
                """UPDATE response_waits SET poll_claim_token=NULL,poll_claimed_at=NULL,
                   updated_at=? WHERE state='WAITING' AND poll_claim_token IS NOT NULL""",
                (now,),
            )
            unknown_runs = {r["run_id"] for r in sending}
            for run in active:
                target = "PAUSED"
                reason = ("Restart recovery: an in-flight message has unknown delivery outcome"
                          if run["id"] in unknown_runs else "Restart recovery: explicit owner resume required")
                self.connection.execute(
                    "UPDATE runs SET status=?,updated_at=? WHERE id=? AND status=?",
                    (target, now, run["id"], run["status"]),
                )
                self._event(run["project_id"], run["id"], "RUN_RECOVERED_PAUSED", run["status"],
                            target, reason, "system", None, now,
                            {"unknown_delivery": run["id"] in unknown_runs})
                recovered["paused_runs"].append(run["id"])
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise
        return recovered
