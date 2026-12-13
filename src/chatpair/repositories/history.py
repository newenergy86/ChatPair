"""Cursor-paginated transcript and project activity retrieval."""
import json
import sqlite3
from chatpair.models.history import HistoryItem, HistoryPage

class HistoryRepository:
    def __init__(self, connection: sqlite3.Connection): self.connection=connection

    def list_transcript(self, project_id: str, run_id: str, *, cursor=None, limit=100):
        if not 1<=limit<=500: raise ValueError("limit must be between 1 and 500")
        self._validate_run(project_id,run_id)
        where="WHERE m.project_id=? AND m.run_id=?"; args=[project_id,run_id]
        if cursor is not None:
            where+=" AND (m.created_at>? OR (m.created_at=? AND m.id>?))"; args.extend([cursor[0],cursor[0],cursor[1]])
        rows=self.connection.execute(f"""SELECT m.id,m.project_id,m.run_id,m.created_at,m.sender_type,m.sender_id,m.recipient_id,
            m.message_type,m.content,m.correlation_id,q.state,q.error,m.metadata_json
            FROM messages m JOIN message_queue q ON q.message_id=m.id {where}
            ORDER BY m.created_at,m.id LIMIT ?""",(*args,limit+1)).fetchall()
        more=len(rows)>limit; rows=rows[:limit]
        items=[HistoryItem(id=r["id"],project_id=r["project_id"],run_id=r["run_id"],kind="message",
            created_at=r["created_at"],actor_type=r["sender_type"],actor_id=r["sender_id"],
            summary=f"{r['message_type']}: {'Владелец' if r['sender_type']=='human_owner' else r['sender_id']} -> {r['recipient_id']}",content=r["content"],
            status=r["state"],correlation_id=r["correlation_id"],
            payload={"sender_type":r["sender_type"],"sender_id":r["sender_id"],"recipient_id":r["recipient_id"],"message_type":r["message_type"],"error":r["error"],"metadata":json.loads(r["metadata_json"])}) for r in rows]
        next_cursor=(rows[-1]["created_at"],rows[-1]["id"]) if more and rows else None
        return HistoryPage(items,next_cursor)

    def list_activity(self, project_id: str, *, run_id=None, cursor=None, limit=100):
        if not 1<=limit<=500: raise ValueError("limit must be between 1 and 500")
        if run_id is not None: self._validate_run(project_id,run_id)
        # Messages, immutable audit events, and decision records are first-class activity items.
        sql="""SELECT * FROM (
            SELECT m.id,m.project_id,m.run_id,'message' AS kind,m.created_at,
                   m.sender_type AS actor_type,m.sender_id AS actor_id,
                   m.message_type AS summary,m.content,q.state AS status,m.correlation_id,
                   json_object('recipient_id',m.recipient_id,'metadata',m.metadata_json,'error',q.error) AS payload_json
              FROM messages m JOIN message_queue q ON q.message_id=m.id
            UNION ALL
            SELECT e.id,e.project_id,e.run_id,'event' AS kind,e.created_at,
                   e.actor_type,e.actor_id,e.event_type AS summary,e.reason AS content,
                   e.outcome AS status,e.correlation_id,e.payload_json
              FROM events e
            UNION ALL
            SELECT d.id,d.project_id,d.run_id,'decision' AS kind,d.created_at,
                   'participant' AS actor_type,d.requester_id AS actor_id,
                   d.action_key AS summary,d.reason AS content,d.status,d.id AS correlation_id,
                   json_object('scope_key',d.scope_key,'context',d.context_json,'resolved_by',d.resolved_by,
                               'resolution_note',d.resolution_note,'consumed_at',d.consumed_at) AS payload_json
              FROM human_decision_requests d
        ) WHERE project_id=?"""
        args=[project_id]
        if run_id is not None: sql+=" AND run_id=?"; args.append(run_id)
        if cursor is not None:
            sql+=" AND (created_at>? OR (created_at=? AND id>?))"; args.extend([cursor[0],cursor[0],cursor[1]])
        sql+=" ORDER BY created_at,id LIMIT ?"; args.append(limit+1)
        rows=self.connection.execute(sql,args).fetchall(); more=len(rows)>limit; rows=rows[:limit]
        items=[]
        for r in rows:
            payload=json.loads(r["payload_json"] or "{}")
            if r["kind"]=="message" and isinstance(payload.get("metadata"),str): payload["metadata"]=json.loads(payload["metadata"])
            if r["kind"]=="decision" and isinstance(payload.get("context"),str): payload["context"]=json.loads(payload["context"])
            items.append(HistoryItem(r["id"],r["project_id"],r["run_id"],r["kind"],r["created_at"],r["actor_type"],r["actor_id"],r["summary"],r["content"],r["status"],r["correlation_id"],payload))
        next_cursor=(rows[-1]["created_at"],rows[-1]["id"]) if more and rows else None
        return HistoryPage(items,next_cursor)

    def _validate_run(self,project_id,run_id):
        if self.connection.execute("SELECT 1 FROM runs WHERE id=? AND project_id=?",(run_id,project_id)).fetchone() is None:
            raise ValueError("Run does not belong to this project")
