"""SQLite persistence for message envelopes and the FIFO delivery queue."""
from datetime import datetime, timezone
import json
import sqlite3
from uuid import uuid4
from chatpair.models.message import MessageEnvelope, MessageType, QueueState, QueuedMessage

def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00","Z")

def _from_row(row: sqlite3.Row) -> QueuedMessage:
    envelope = MessageEnvelope(
        message_id=row["id"], project_id=row["project_id"], run_id=row["run_id"],
        conversation_id=row["conversation_id"], sender_id=row["sender_id"], recipient_id=row["recipient_id"],
        message_type=MessageType(row["message_type"]), content=row["content"],
        correlation_id=row["correlation_id"], created_at=row["created_at"],
        status=QueueState(row["state"]), metadata=json.loads(row["metadata_json"]),
        sender_type=row["sender_type"])
    return QueuedMessage(envelope,row["idempotency_key"],QueueState(row["state"]),row["enqueued_at"],row["updated_at"],row["error"])

_SELECT = """SELECT m.*,q.state,q.enqueued_at,q.updated_at,q.error
             FROM messages m JOIN message_queue q ON q.message_id=m.id"""

class MessageRepository:
    def __init__(self, connection: sqlite3.Connection):
        self._connection = connection

    def enqueue(self, *, project_id: str, run_id: str, conversation_id: str,
                sender_id: str | None, recipient_id: str, message_type: MessageType,
                content: str, correlation_id: str, idempotency_key: str,
                metadata: dict | None = None, sender_type: str = "participant") -> QueuedMessage:
        with self._connection:
            return self.enqueue_in_transaction(
                project_id=project_id, run_id=run_id, conversation_id=conversation_id,
                sender_id=sender_id, recipient_id=recipient_id, message_type=message_type,
                content=content, correlation_id=correlation_id,
                idempotency_key=idempotency_key, metadata=metadata, sender_type=sender_type)

    def enqueue_in_transaction(self, *, project_id: str, run_id: str, conversation_id: str,
                               sender_id: str | None, recipient_id: str, message_type: MessageType,
                               content: str, correlation_id: str, idempotency_key: str,
                               metadata: dict | None = None, sender_type: str = "participant") -> QueuedMessage:
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key must be non-empty")
        now, message_id = _now(), str(uuid4())
        envelope = MessageEnvelope(message_id,project_id,run_id,conversation_id,sender_id,recipient_id,
                                   message_type,content,correlation_id,now,metadata=metadata or {},
                                   sender_type=sender_type)
        metadata_json = json.dumps(envelope.metadata,ensure_ascii=False,sort_keys=True)
        self._connection.execute("""INSERT INTO messages
            (id,project_id,run_id,conversation_id,sender_type,sender_id,recipient_id,message_type,content,
             correlation_id,idempotency_key,metadata_json,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (message_id,project_id,run_id,conversation_id,sender_type,sender_id,recipient_id,message_type.value,
             content,correlation_id,idempotency_key,metadata_json,now))
        self._connection.execute("INSERT INTO message_queue(message_id,state,enqueued_at,updated_at) VALUES (?,'QUEUED',?,?)",
                                 (message_id,now,now))
        result = self.get(message_id)
        assert result is not None
        return result

    def get(self, message_id: str) -> QueuedMessage | None:
        row = self._connection.execute(_SELECT+" WHERE m.id=?",(message_id,)).fetchone()
        return _from_row(row) if row else None

    def get_by_idempotency(self, project_id: str, run_id: str, key: str) -> QueuedMessage | None:
        row = self._connection.execute(_SELECT+" WHERE m.project_id=? AND m.run_id=? AND m.idempotency_key=?",
                                       (project_id,run_id,key)).fetchone()
        return _from_row(row) if row else None

    def next_queued(self, project_id: str | None = None, run_id: str | None = None) -> QueuedMessage | None:
        sql = _SELECT + """ WHERE q.state='QUEUED'
                AND EXISTS (SELECT 1 FROM runs r WHERE r.id=m.run_id
                            AND r.project_id=m.project_id AND r.status='RUNNING')"""
        params = []
        if project_id is not None:
            sql += " AND m.project_id=?"; params.append(project_id)
        if run_id is not None:
            sql += " AND m.run_id=?"; params.append(run_id)
        row = self._connection.execute(sql + " ORDER BY q.queue_id LIMIT 1", params).fetchone()
        return _from_row(row) if row else None

    def set_state(self, message_id: str, state: QueueState, error: str | None = None) -> None:
        with self._connection:
            cur = self._connection.execute("""UPDATE message_queue SET state=?,updated_at=?,error=?
                WHERE message_id=? AND state IN ('QUEUED','SENDING')""",(state.value,_now(),error,message_id))
            if cur.rowcount != 1:
                raise ValueError("message queue state transition is not valid")

    def list_for_run(self, project_id: str, run_id: str) -> list[QueuedMessage]:
        rows = self._connection.execute(_SELECT+" WHERE m.project_id=? AND m.run_id=? ORDER BY m.created_at,m.id",
                                        (project_id,run_id)).fetchall()
        return [_from_row(row) for row in rows]
