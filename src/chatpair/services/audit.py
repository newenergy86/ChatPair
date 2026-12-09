"""Append-only audit recording and cursor-based audit retrieval."""
import json
import sqlite3
from chatpair.models.audit import AuditPage
from chatpair.models.event import Event
from chatpair.repositories.events import EventRepository

class AuditLog:
    """Formal audit facade over the existing append-only events table."""
    def __init__(self, connection: sqlite3.Connection):
        self.connection=connection
        self.events=EventRepository(connection)

    def record(self, project_id: str, event_type: str, **fields) -> Event:
        return self.events.record(project_id,event_type,**fields)

    def list_events(self, project_id: str, *, run_id=None, event_type=None,
                    actor_type=None, actor_id=None, correlation_id=None,
                    cursor=None, limit=100) -> AuditPage:
        if not 1<=limit<=500: raise ValueError("limit must be between 1 and 500")
        sql="SELECT * FROM events WHERE project_id=?"; args=[project_id]
        for column,value in (("run_id",run_id),("event_type",event_type),
                             ("actor_type",actor_type),("actor_id",actor_id),
                             ("correlation_id",correlation_id)):
            if value is not None: sql+=f" AND {column}=?"; args.append(value)
        if cursor is not None:
            sql+=" AND (created_at>? OR (created_at=? AND id>?))"; args.extend([cursor[0],cursor[0],cursor[1]])
        sql+=" ORDER BY created_at,id LIMIT ?"; args.append(limit+1)
        rows=self.connection.execute(sql,args).fetchall(); more=len(rows)>limit; rows=rows[:limit]
        events=[Event(id=r["id"],project_id=r["project_id"],run_id=r["run_id"],event_type=r["event_type"],
            actor_type=r["actor_type"],actor_id=r["actor_id"],target_type=r["target_type"],target_id=r["target_id"],
            outcome=r["outcome"],reason=r["reason"],correlation_id=r["correlation_id"],
            payload=json.loads(r["payload_json"]),created_at=r["created_at"]) for r in rows]
        next_cursor=(rows[-1]["created_at"],rows[-1]["id"]) if more and rows else None
        return AuditPage(events,next_cursor)
