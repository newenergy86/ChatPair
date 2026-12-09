"""Provenance-aware project memory lifecycle."""
from datetime import datetime, timezone
import json
import sqlite3
from uuid import uuid4
from chatpair.repositories.memory import ProjectMemoryRepository

class ProjectMemoryService:
    SOURCE_TYPES={"message","event","decision","manual"}
    ACTOR_TYPES={"participant","human_owner","system"}

    def __init__(self, connection: sqlite3.Connection):
        self.connection=connection
        self.repo=ProjectMemoryRepository(connection)

    def propose(self, *, project_id: str, memory_key: str, category: str, content: dict,
                source_type: str, source_id: str | None, created_by_type: str,
                created_by_id: str | None=None, supersedes_entry_id: str | None=None):
        memory_key=self._required(memory_key,"memory_key"); category=self._required(category,"category")
        if not isinstance(content,dict) or not content: raise ValueError("Memory content must be a non-empty object")
        try: json.dumps(content,ensure_ascii=False,sort_keys=True)
        except (TypeError,ValueError) as exc: raise ValueError("Memory content must be JSON serializable") from exc
        if not isinstance(source_type,str) or source_type not in self.SOURCE_TYPES: raise ValueError("Unsupported memory source type")
        if source_type=="manual":
            if source_id is not None: raise ValueError("Manual memory must not have a source ID")
        else:
            source_id=self._required(source_id,"source_id")
            self._validate_source(project_id,source_type,source_id)
        if not isinstance(created_by_type,str) or created_by_type not in self.ACTOR_TYPES: raise ValueError("Unsupported memory author type")
        if created_by_type=="participant":
            created_by_id=self._required(created_by_id,"created_by_id")
            participant=self.connection.execute("SELECT 1 FROM participants WHERE id=? AND project_id=?",(created_by_id,project_id)).fetchone()
            if participant is None: raise ValueError("Memory author does not belong to this project")
        elif created_by_type=="human_owner":
            if created_by_id not in {None,"human_owner"}: raise ValueError("Human-owner identity must come from trusted application context")
            created_by_id="human_owner"
        elif created_by_id is not None:
            created_by_id=self._required(created_by_id,"created_by_id")
        if supersedes_entry_id is not None:
            previous=self.repo.get(supersedes_entry_id)
            if previous is None or previous.project_id!=project_id or previous.category!=category or previous.memory_key!=memory_key or previous.status!="APPROVED":
                raise ValueError("Superseded entry must be an approved entry with the same project, category and key")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            entry=self.repo.create(project_id=project_id,memory_key=memory_key,category=category,content=content,
                source_type=source_type,source_id=source_id,created_by_type=created_by_type,
                created_by_id=created_by_id,supersedes_entry_id=supersedes_entry_id)
            self._event(project_id,"PROJECT_MEMORY_PROPOSED",{"entry_id":entry.id,"memory_key":memory_key,
                "category":category,"source_type":source_type,"source_id":source_id,"created_by_type":created_by_type,"created_by_id":created_by_id})
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction: self.connection.rollback()
            raise
        return self.repo.get(entry.id)

    def approve(self, *, entry_id: str, approved_by_role: str):
        self._require_owner(approved_by_role)
        entry=self.repo.get(entry_id)
        if entry is None: raise ValueError("Memory entry not found")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            current=self.repo.get(entry_id)
            if current is None or current.status!="PROPOSED": raise ValueError("Only proposed memory can be approved")
            existing=self.repo.find_approved_key(current.project_id,current.category,current.memory_key)
            if existing is not None:
                if current.supersedes_entry_id!=existing.id:
                    raise ValueError("An approved entry already exists for this key; explicitly supersede its exact ID")
                self.repo.supersede(existing.id)
            elif current.supersedes_entry_id is not None:
                raise ValueError("The referenced approved entry is no longer current")
            now=self._now()
            approved=self.repo.update_status(entry_id,status="APPROVED",approved_by="human_owner",approved_at=now)
            self._event(entry.project_id,"PROJECT_MEMORY_APPROVED",{"entry_id":entry_id,"memory_key":entry.memory_key,
                "category":entry.category,"supersedes_entry_id":current.supersedes_entry_id,"approved_by":"human_owner"},
                actor_type="human_owner",actor_id="human_owner")
            if existing is not None:
                self._event(entry.project_id,"PROJECT_MEMORY_SUPERSEDED",{"entry_id":existing.id,"superseded_by":entry_id,
                    "memory_key":entry.memory_key,"category":entry.category},actor_type="human_owner",actor_id="human_owner")
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction: self.connection.rollback()
            raise
        return self.repo.get(approved.id)

    def reject(self, *, entry_id: str, rejected_by_role: str, reason: str):
        self._require_owner(rejected_by_role); reason=self._required(reason,"reason")
        entry=self.repo.get(entry_id)
        if entry is None: raise ValueError("Memory entry not found")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            rejected=self.repo.update_status(entry_id,status="REJECTED")
            self._event(entry.project_id,"PROJECT_MEMORY_REJECTED",{"entry_id":entry_id,"memory_key":entry.memory_key,
                "category":entry.category,"reason":reason},actor_type="human_owner",actor_id="human_owner",reason=reason,outcome="REJECTED")
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction: self.connection.rollback()
            raise
        return self.repo.get(rejected.id)

    def link_source(self, *, entry_id: str, source_type: str, source_id: str | None):
        entry=self.repo.get(entry_id)
        if entry is None: raise ValueError("Memory entry not found")
        if not isinstance(source_type,str) or source_type not in self.SOURCE_TYPES: raise ValueError("Unsupported memory source type")
        if source_type=="manual":
            if source_id is not None: raise ValueError("Manual source must not have an ID")
        else:
            source_id=self._required(source_id,"source_id"); self._validate_source(entry.project_id,source_type,source_id)
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            link_id=self.repo.add_link(project_id=entry.project_id,entry_id=entry_id,source_type=source_type,source_id=source_id)
            self._event(entry.project_id,"PROJECT_MEMORY_SOURCE_LINKED",{"entry_id":entry_id,"source_type":source_type,"source_id":source_id})
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction: self.connection.rollback()
            raise
        return link_id

    def approved_context(self, project_id: str, *, category: str | None=None):
        return self.repo.list_approved(project_id,category=category)

    def list_entries(self, project_id: str, *, status=None, category=None, limit=100):
        return self.repo.list_for_project(project_id,status=status,category=category,limit=limit)

    def _validate_source(self,project_id,source_type,source_id):
        table={"message":"messages","event":"events","decision":"human_decision_requests"}[source_type]
        if self.connection.execute(f"SELECT 1 FROM {table} WHERE id=? AND project_id=?",(source_id,project_id)).fetchone() is None:
            raise ValueError("Memory source does not exist in this project")

    def _event(self,project_id,event_type,payload,*,actor_type="system",actor_id=None,reason=None,outcome="SUCCESS"):
        now=self._now()
        self.connection.execute("""INSERT INTO events(id,project_id,event_type,actor_type,actor_id,target_type,target_id,outcome,reason,payload_json,created_at)
            VALUES(?,?,? ,?,?, 'project_memory',?,?,?,?,?)""",
            (str(uuid4()),project_id,event_type,actor_type,actor_id,payload.get("entry_id"),outcome,reason,
             json.dumps(payload,ensure_ascii=False,sort_keys=True),now))

    @staticmethod
    def _require_owner(role):
        if role!="human_owner": raise PermissionError("Only the authenticated human owner may approve or reject project memory")
    @staticmethod
    def _required(value,name):
        if not isinstance(value,str) or not value.strip(): raise ValueError(f"{name} must not be empty")
        return value.strip()
    @staticmethod
    def _now(): return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00","Z")
