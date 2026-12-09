"""SQLite repository for curated project memory."""
from datetime import datetime, timezone
import json
import sqlite3
from uuid import uuid4
from chatpair.models.memory import ProjectMemoryEntry

def _now(): return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00","Z")
def _from_row(row):
    if row is None: return None
    values=dict(row); values["content"]=json.loads(values.pop("content_json")); return ProjectMemoryEntry(**values)

class ProjectMemoryRepository:
    def __init__(self, connection: sqlite3.Connection): self.connection=connection
    def create(self, *, project_id, memory_key, category, content, source_type, source_id, created_by_type, created_by_id, supersedes_entry_id=None):
        entry_id,now=str(uuid4()),_now()
        self.connection.execute("""INSERT INTO project_memory_entries(
            id,project_id,memory_key,category,content_json,status,source_type,source_id,
            created_by_type,created_by_id,supersedes_entry_id,created_at,updated_at)
            VALUES(?,?,?,?,?,'PROPOSED',?,?,?,?,?,?,?)""",
            (entry_id,project_id,memory_key,category,json.dumps(content,ensure_ascii=False,sort_keys=True),
             source_type,source_id,created_by_type,created_by_id,supersedes_entry_id,now,now))
        return self.get(entry_id)
    def get(self,entry_id): return _from_row(self.connection.execute("SELECT * FROM project_memory_entries WHERE id=?",(entry_id,)).fetchone())
    def list_for_project(self,project_id,*,status=None,category=None,limit=100):
        if not 1<=limit<=500: raise ValueError("limit must be between 1 and 500")
        sql="SELECT * FROM project_memory_entries WHERE project_id=?"; args=[project_id]
        if status is not None: sql+=" AND status=?"; args.append(status)
        if category is not None: sql+=" AND category=?"; args.append(category)
        sql+=" ORDER BY created_at,id LIMIT ?"; args.append(limit)
        return [_from_row(r) for r in self.connection.execute(sql,args).fetchall()]
    def find_approved_key(self,project_id,category,memory_key):
        return _from_row(self.connection.execute("SELECT * FROM project_memory_entries WHERE project_id=? AND category=? AND memory_key=? AND status='APPROVED'",(project_id,category,memory_key)).fetchone())
    def list_approved(self,project_id,*,category=None):
        sql="SELECT * FROM project_memory_entries WHERE project_id=? AND status='APPROVED'"; args=[project_id]
        if category is not None: sql+=" AND category=?"; args.append(category)
        sql+=" ORDER BY category,memory_key"
        return [_from_row(r) for r in self.connection.execute(sql,args).fetchall()]
    def update_status(self,entry_id,*,status,approved_by=None,approved_at=None):
        cur=self.connection.execute("""UPDATE project_memory_entries SET status=?,approved_by=?,approved_at=?,updated_at=?
            WHERE id=? AND status='PROPOSED'""",(status,approved_by,approved_at,_now(),entry_id))
        if cur.rowcount!=1: raise ValueError("Memory entry is missing or no longer proposed")
        return self.get(entry_id)
    def supersede(self,entry_id):
        cur=self.connection.execute("""UPDATE project_memory_entries SET status='SUPERSEDED',updated_at=?
            WHERE id=? AND status='APPROVED'""",(_now(),entry_id))
        if cur.rowcount!=1: raise ValueError("Only an approved memory entry can be superseded")
        return self.get(entry_id)
    def add_link(self,*,project_id,entry_id,source_type,source_id):
        link_id=str(uuid4()); now=_now()
        self.connection.execute("INSERT INTO project_memory_links(id,project_id,entry_id,source_type,source_id,created_at) VALUES(?,?,?,?,?,?)",(link_id,project_id,entry_id,source_type,source_id,now))
        return link_id
    def list_links(self,entry_id):
        return [dict(r) for r in self.connection.execute("SELECT source_type,source_id,created_at FROM project_memory_links WHERE entry_id=? ORDER BY created_at,id",(entry_id,)).fetchall()]
