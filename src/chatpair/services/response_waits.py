"""Persistent, non-blocking response wait orchestration for delivered messages."""
from datetime import datetime, timedelta
import json
import sqlite3
from pathlib import Path
from uuid import uuid4

from chatpair.adapters.protocol import AdapterResponse, AdapterResponseState, ResponseObserver
from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.models.message import MessageEnvelope, MessageType
from chatpair.repositories.messages import MessageRepository
from chatpair.services.state import utc_now


TERMINAL_WAIT_STATES = {"COMPLETE", "FAILED", "UNKNOWN", "TIMED_OUT", "CANCELLED"}


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _plus(value: str, seconds: float) -> str:
    return (_parse(value) + timedelta(seconds=seconds)).isoformat(timespec="microseconds").replace("+00:00", "Z")


class ResponseWaitManager:
    """Schedules response snapshots; it never resubmits the original message."""

    def __init__(self, database_path: Path, clock=utc_now, *, migrations_managed: bool = False):
        self.database_path = Path(database_path)
        self.clock = clock
        self.migrations_managed = migrations_managed

    def _ensure_schema(self, connection: sqlite3.Connection) -> None:
        if not self.migrations_managed:
            apply_migrations(connection)

    def start(self, message_id: str, idempotency_key: str, *, poll_interval_seconds: float = 1.0) -> dict:
        if isinstance(poll_interval_seconds, bool) or not isinstance(poll_interval_seconds, (int, float)) or poll_interval_seconds <= 0:
            raise ValueError("poll_interval_seconds must be positive")
        now = self.clock()
        with open_database(self.database_path) as connection:
            self._ensure_schema(connection)
            row = connection.execute(
                """SELECT m.project_id,m.run_id,m.id,q.state,r.status,r.response_started_at,
                          r.response_timeout_seconds
                   FROM messages m JOIN message_queue q ON q.message_id=m.id
                   JOIN runs r ON r.id=m.run_id AND r.project_id=m.project_id
                   WHERE m.id=? AND m.idempotency_key=?""",
                (message_id, idempotency_key),
            ).fetchone()
            if row is None:
                raise ValueError("message and idempotency key do not match")
            if row["state"] != "DELIVERED":
                raise ValueError("response waiting requires confirmed message delivery")
            existing = connection.execute("SELECT * FROM response_waits WHERE message_id=?", (message_id,)).fetchone()
            if existing:
                return dict(existing)
            if row["response_started_at"] is None:
                raise ValueError("run has no active response deadline")
            if row["status"] != "RUNNING":
                raise ValueError("response waiting requires a RUNNING run")
            deadline = _plus(row["response_started_at"], row["response_timeout_seconds"])
            wait_id = str(uuid4())
            connection.execute(
                """INSERT INTO response_waits
                   (id,project_id,run_id,message_id,idempotency_key,state,poll_interval_seconds,
                    poll_count,started_at,next_poll_at,deadline_at,created_at,updated_at)
                   VALUES(?,?,?,?,?,'WAITING',?,0,?,?,?,?,?)""",
                (wait_id,row["project_id"],row["run_id"],message_id,idempotency_key,
                 float(poll_interval_seconds),now,now,deadline,now,now),
            )
            self._event(connection,row["project_id"],row["run_id"],"RESPONSE_WAIT_STARTED",
                        "Response observation scheduled",now,{"message_id":message_id,"deadline_at":deadline,
                        "poll_interval_seconds":float(poll_interval_seconds)})
            return dict(connection.execute("SELECT * FROM response_waits WHERE id=?", (wait_id,)).fetchone())

    def list_due(self, *, limit: int = 100) -> list[dict]:
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 1000:
            raise ValueError("limit must be an integer from 1 to 1000")
        now = self.clock()
        with open_database(self.database_path) as connection:
            self._ensure_schema(connection)
            rows = connection.execute(
                """SELECT w.* FROM response_waits w JOIN runs r ON r.id=w.run_id
                   WHERE w.state='WAITING' AND r.status='RUNNING'
                     AND (w.next_poll_at<=? OR w.deadline_at<=?)
                   ORDER BY w.deadline_at,w.next_poll_at,w.created_at LIMIT ?""",
                (now,now,limit),
            ).fetchall()
            return [dict(row) for row in rows]

    def get(self, message_id: str) -> dict | None:
        with open_database(self.database_path) as connection:
            self._ensure_schema(connection)
            row = connection.execute("SELECT * FROM response_waits WHERE message_id=?", (message_id,)).fetchone()
            return dict(row) if row else None

    def poll_once(self, message_id: str, observer: ResponseObserver) -> dict:
        """Claim one due wait, perform one snapshot, and commit only while owning the claim."""
        claim_token = str(uuid4())
        with open_database(self.database_path) as connection:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                """SELECT w.*,m.id AS msg_id,m.project_id AS msg_project,m.run_id AS msg_run,
                          m.conversation_id,m.sender_type,m.sender_id,m.recipient_id,m.message_type,m.content,
                          m.correlation_id,m.created_at AS message_created_at,m.metadata_json,
                          q.state AS queue_state,r.status AS run_status
                   FROM response_waits w JOIN messages m ON m.id=w.message_id
                   JOIN message_queue q ON q.message_id=m.id
                   JOIN runs r ON r.id=w.run_id WHERE w.message_id=?""", (message_id,)
            ).fetchone()
            if row is None:
                raise ValueError("response wait not found")
            wait = dict(row)
            if wait["state"] in TERMINAL_WAIT_STATES or wait["run_status"] != "RUNNING":
                return wait
            now = self.clock()
            if _parse(now) >= _parse(wait["deadline_at"]):
                return self._finish(connection,wait,"TIMED_OUT","Response deadline exceeded",now)
            if _parse(now) < _parse(wait["next_poll_at"]) or wait["poll_claim_token"] is not None:
                return wait
            claimed = connection.execute(
                """UPDATE response_waits SET poll_claim_token=?,poll_claimed_at=?,updated_at=?
                   WHERE id=? AND state='WAITING' AND poll_claim_token IS NULL
                     AND next_poll_at<=?""",
                (claim_token,now,now,wait["id"],now),
            )
            if claimed.rowcount != 1:
                return dict(connection.execute(
                    "SELECT * FROM response_waits WHERE id=?", (wait["id"],)
                ).fetchone())

        envelope = MessageEnvelope(
            message_id=wait["msg_id"], project_id=wait["msg_project"], run_id=wait["msg_run"],
            conversation_id=wait["conversation_id"], sender_id=wait["sender_id"],
            recipient_id=wait["recipient_id"], message_type=MessageType(wait["message_type"]),
            content=wait["content"], correlation_id=wait["correlation_id"],
            created_at=wait["message_created_at"], metadata=json.loads(wait["metadata_json"]),
            sender_type=wait["sender_type"],
        )
        try:
            snapshot = observer.get_response(envelope, wait["idempotency_key"])
            if not isinstance(snapshot, AdapterResponse):
                raise TypeError("response observer returned an invalid snapshot")
        except Exception as exc:
            now = self.clock()
            with open_database(self.database_path) as connection:
                self._ensure_schema(connection)
                current = connection.execute(
                    "SELECT * FROM response_waits WHERE id=? AND poll_claim_token=? AND state='WAITING'",
                    (wait["id"],claim_token),
                ).fetchone()
                if current is None:
                    return dict(connection.execute(
                        "SELECT * FROM response_waits WHERE id=?", (wait["id"],)
                    ).fetchone())
                return self._finish(connection,dict(current),"UNKNOWN",
                                    f"Response observation failed: {exc}",now,
                                    claim_token=claim_token)

        now = self.clock()
        with open_database(self.database_path) as connection:
            self._ensure_schema(connection)
            current_row = connection.execute(
                "SELECT * FROM response_waits WHERE id=?", (wait["id"],)
            ).fetchone()
            if current_row is None:
                raise ValueError("response wait disappeared")
            current = dict(current_row)
            if current["state"] in TERMINAL_WAIT_STATES or current["poll_claim_token"] != claim_token:
                return current
            if snapshot.state == AdapterResponseState.PENDING:
                updated = connection.execute(
                    """UPDATE response_waits SET poll_count=poll_count+1,next_poll_at=?,
                       poll_claim_token=NULL,poll_claimed_at=NULL,updated_at=?
                       WHERE id=? AND state='WAITING' AND poll_claim_token=?""",
                    (_plus(now,current["poll_interval_seconds"]),now,current["id"],claim_token),
                )
                if updated.rowcount == 1:
                    self._event(connection,current["project_id"],current["run_id"],"RESPONSE_POLL_PENDING",
                                "Adapter response is still pending",now,{"message_id":message_id})
                return dict(connection.execute("SELECT * FROM response_waits WHERE id=?", (current["id"],)).fetchone())
            if snapshot.state == AdapterResponseState.COMPLETE:
                # Wait completion, claim release, run timer reset, event and reply enqueue are atomic.
                connection.execute("BEGIN IMMEDIATE")
                updated = connection.execute(
                    """UPDATE response_waits SET state='COMPLETE',poll_count=poll_count+1,
                       completed_at=?,updated_at=?,reply_type=?,reply_content=?,
                       poll_claim_token=NULL,poll_claimed_at=NULL
                       WHERE id=? AND state='WAITING' AND poll_claim_token=?""",
                    (now,now,snapshot.reply.message_type.value if snapshot.reply else None,
                     snapshot.reply.content if snapshot.reply else None,current["id"],claim_token),
                )
                if updated.rowcount == 1:
                    connection.execute("UPDATE runs SET response_started_at=NULL,updated_at=? WHERE id=?",
                                       (now,current["run_id"]))
                    self._event(connection,current["project_id"],current["run_id"],"RESPONSE_COMPLETED",
                                "Adapter confirmed response completion",now,{"message_id":message_id})
                    if snapshot.reply is not None:
                        repository = MessageRepository(connection)
                        reply_key = f"reply:{message_id}"
                        if wait["sender_type"] in {"human_owner", "system"}:
                            original = connection.execute("SELECT metadata_json FROM messages WHERE id=?", (message_id,)).fetchone()
                            original_metadata = json.loads(original["metadata_json"]) if original else {}
                            self._event(connection,current["project_id"],current["run_id"],
                                "OWNER_REPLY_RECEIVED" if wait["sender_type"] == "human_owner" else "SYSTEM_REPLY_RECEIVED",snapshot.reply.content,now,
                                {"message_id":message_id,"in_reply_to":message_id,
                                 "actor_type":"participant","actor_id":wait["recipient_id"],
                                 "message_type":snapshot.reply.message_type.value,
                                 "workflow_task_id":original_metadata.get("workflow_task_id"),
                                 "workflow_stage_id":original_metadata.get("workflow_stage_id")})
                        elif repository.get_by_idempotency(current["project_id"],current["run_id"],reply_key) is None:
                            repository.enqueue_in_transaction(
                                project_id=current["project_id"],run_id=current["run_id"],
                                conversation_id=wait["conversation_id"],
                                sender_id=wait["recipient_id"],recipient_id=wait["sender_id"],
                                message_type=snapshot.reply.message_type,content=snapshot.reply.content,
                                correlation_id=wait["correlation_id"],
                                idempotency_key=reply_key,metadata={"in_reply_to":message_id},
                            )
                return dict(connection.execute("SELECT * FROM response_waits WHERE id=?", (current["id"],)).fetchone())
            return self._finish(connection,current,snapshot.state.value,
                                snapshot.error or "Response observation failed",now,
                                claim_token=claim_token)

    def cancel(self, message_id: str, *, reason: str = "Response wait cancelled by owner") -> dict:
        if not isinstance(reason,str) or not reason.strip():
            raise ValueError("cancellation reason is required")
        now = self.clock()
        with open_database(self.database_path) as connection:
            self._ensure_schema(connection)
            row = connection.execute("SELECT * FROM response_waits WHERE message_id=?", (message_id,)).fetchone()
            if row is None:
                raise ValueError("response wait not found")
            wait = dict(row)
            if wait["state"] in TERMINAL_WAIT_STATES:
                return wait
            connection.execute("""UPDATE response_waits SET state='CANCELLED',completed_at=?,updated_at=?,error=?,
                               poll_claim_token=NULL,poll_claimed_at=NULL WHERE id=? AND state='WAITING'""",
                               (now,now,reason,wait["id"]))
            connection.execute("UPDATE runs SET response_started_at=NULL,updated_at=? WHERE id=?",
                               (now,wait["run_id"]))
            self._pause_run(connection,wait["run_id"],reason,now)
            self._event(connection,wait["project_id"],wait["run_id"],"RESPONSE_WAIT_CANCELLED",
                        reason,now,{"message_id":message_id})
            return dict(connection.execute("SELECT * FROM response_waits WHERE id=?", (wait["id"],)).fetchone())

    def _finish(self, connection: sqlite3.Connection, wait: dict, state: str, error: str, now: str,
                *, claim_token: str | None = None) -> dict:
        if claim_token is None:
            connection.execute(
                """UPDATE response_waits SET state=?,completed_at=?,updated_at=?,error=?,
                   poll_claim_token=NULL,poll_claimed_at=NULL WHERE id=? AND state='WAITING'""",
                (state,now,now,error,wait["id"]),
            )
        else:
            updated = connection.execute(
                """UPDATE response_waits SET state=?,completed_at=?,updated_at=?,error=?,
                   poll_claim_token=NULL,poll_claimed_at=NULL
                   WHERE id=? AND state='WAITING' AND poll_claim_token=?""",
                (state,now,now,error,wait["id"],claim_token),
            )
            if updated.rowcount != 1:
                return dict(connection.execute(
                    "SELECT * FROM response_waits WHERE id=?", (wait["id"],)
                ).fetchone())
        connection.execute("UPDATE runs SET response_started_at=NULL,updated_at=? WHERE id=?",
                           (now,wait["run_id"]))
        self._pause_run(connection,wait["run_id"],error,now)
        self._event(connection,wait["project_id"],wait["run_id"],f"RESPONSE_{state}",
                    error,now,{"message_id":wait["message_id"]})
        return dict(connection.execute("SELECT * FROM response_waits WHERE id=?", (wait["id"],)).fetchone())

    @staticmethod
    def _pause_run(connection: sqlite3.Connection, run_id: str, reason: str, now: str) -> None:
        run = connection.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        if run is not None and run["status"] == "RUNNING":
            connection.execute("UPDATE runs SET status='PAUSED',updated_at=? WHERE id=? AND status='RUNNING'",
                               (now,run_id))
            ResponseWaitManager._event(connection,run["project_id"],run_id,"RUN_STATE_CHANGED",
                reason,now,{"previous_status":"RUNNING","next_status":"PAUSED"})

    @staticmethod
    def _event(connection: sqlite3.Connection, project_id: str, run_id: str, event_type: str,
               reason: str, now: str, payload: dict) -> None:
        connection.execute(
            """INSERT INTO events(id,project_id,run_id,event_type,actor_type,target_type,target_id,
               outcome,reason,payload_json,created_at) VALUES(?,?,?,?,'system','message',?,?,?, ?,?)""",
            (str(uuid4()),project_id,run_id,event_type,payload.get("message_id",run_id),
             "PAUSED" if event_type.startswith("RESPONSE_") else "RUNNING",reason,
             json.dumps(payload,sort_keys=True),now),
        )
