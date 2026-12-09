"""Persistence operations for the human decision queue."""

from datetime import datetime, timezone
import json
import sqlite3
from uuid import uuid4

from chatpair.models.decision import HumanDecisionRequest


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _from_row(row: sqlite3.Row | None) -> HumanDecisionRequest | None:
    if row is None:
        return None
    values = dict(row)
    values["context"] = json.loads(values.pop("context_json"))
    return HumanDecisionRequest(**values)


class HumanDecisionRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def create(
        self, *, project_id: str, run_id: str, requester_id: str,
        action_key: str, scope_key: str | None, reason: str,
        context: dict, idempotency_key: str,
    ) -> tuple[HumanDecisionRequest, bool]:
        if not all(isinstance(value, str) and value.strip() for value in
                   (project_id, run_id, requester_id, action_key, reason, idempotency_key)):
            raise ValueError("Project, run, requester, action, reason and idempotency key are required")
        if scope_key is not None and (not isinstance(scope_key, str) or not scope_key.strip()):
            raise ValueError("scope_key must be a non-empty string when provided")
        if not isinstance(context, dict):
            raise ValueError("context must be a dictionary")
        try:
            context_json = json.dumps(context, ensure_ascii=False, sort_keys=True)
        except (TypeError, ValueError) as exc:
            raise ValueError("context must be JSON serializable") from exc

        now, request_id = _now(), str(uuid4())
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            existing = self.get_by_idempotency(project_id, run_id, idempotency_key)
            if existing is not None:
                expected = (requester_id, action_key, scope_key, reason, context)
                actual = (existing.requester_id, existing.action_key, existing.scope_key,
                          existing.reason, existing.context)
                if expected != actual:
                    raise ValueError("idempotency key already belongs to a different decision request")
                self._connection.commit()
                return existing, False

            run = self._connection.execute(
                "SELECT status FROM runs WHERE id=? AND project_id=?", (run_id, project_id)
            ).fetchone()
            if run is None:
                raise ValueError("Run does not belong to this project")
            if run["status"] == "HUMAN_REQUIRED":
                pending = self._connection.execute(
                    """SELECT resume_status FROM human_decision_requests
                       WHERE project_id=? AND run_id=? AND status='PENDING'
                       ORDER BY created_at,id LIMIT 1""", (project_id, run_id)
                ).fetchone()
                if pending is None:
                    raise ValueError("Run is HUMAN_REQUIRED without a pending decision request")
                resume_status = pending["resume_status"]
            elif run["status"] in {"RUNNING", "PAUSED"}:
                resume_status = run["status"]
            else:
                raise ValueError(f"Cannot request a human decision while run is {run['status']}")

            self._connection.execute(
                """INSERT INTO human_decision_requests
                   (id,project_id,run_id,requester_id,action_key,scope_key,reason,context_json,
                    idempotency_key,status,resume_status,created_at,updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,'PENDING',?,?,?)""",
                (request_id, project_id, run_id, requester_id, action_key, scope_key, reason,
                 context_json, idempotency_key, resume_status, now, now),
            )
            updated = self._connection.execute(
                """UPDATE runs SET status='HUMAN_REQUIRED', updated_at=?
                   WHERE id=? AND project_id=? AND status IN ('RUNNING','PAUSED','HUMAN_REQUIRED')""",
                (now, run_id, project_id),
            )
            if updated.rowcount != 1:
                raise ValueError("Run state changed while submitting the human decision request")
            self._connection.commit()
        except Exception:
            if self._connection.in_transaction:
                self._connection.rollback()
            raise

        result = self.get(request_id)
        assert result is not None
        return result, True

    def get(self, request_id: str) -> HumanDecisionRequest | None:
        row = self._connection.execute(
            "SELECT * FROM human_decision_requests WHERE id=?", (request_id,)
        ).fetchone()
        return _from_row(row)

    def get_by_idempotency(self, project_id: str, run_id: str, key: str) -> HumanDecisionRequest | None:
        row = self._connection.execute(
            """SELECT * FROM human_decision_requests
               WHERE project_id=? AND run_id=? AND idempotency_key=?""",
            (project_id, run_id, key),
        ).fetchone()
        return _from_row(row)

    def consume_approved(
        self, *, project_id: str, run_id: str, requester_id: str,
        action_key: str, scope_key: str | None,
    ) -> HumanDecisionRequest | None:
        """Consume one exact, owner-approved request once, immediately before execution."""
        now = _now()
        with self._connection:
            row = self._connection.execute(
                """SELECT id FROM human_decision_requests
                   WHERE project_id=? AND run_id=? AND requester_id=? AND action_key=?
                     AND scope_key IS ? AND status='APPROVED' AND consumed_at IS NULL
                     AND EXISTS (SELECT 1 FROM runs r WHERE r.id=? AND r.project_id=? AND r.status='RUNNING')
                   ORDER BY resolved_at,id LIMIT 1""",
                (project_id, run_id, requester_id, action_key, scope_key, run_id, project_id),
            ).fetchone()
            if row is None:
                return None
            updated = self._connection.execute(
                """UPDATE human_decision_requests SET consumed_at=?,updated_at=?
                   WHERE id=? AND status='APPROVED' AND consumed_at IS NULL
                     AND EXISTS (SELECT 1 FROM runs r WHERE r.id=? AND r.project_id=? AND r.status='RUNNING')""",
                (now, now, row["id"], run_id, project_id),
            )
            if updated.rowcount != 1:
                return None
        return self.get(row["id"])

    def list_pending(self, project_id: str, limit: int = 100) -> list[HumanDecisionRequest]:
        if limit <= 0:
            raise ValueError("limit must be greater than zero")
        rows = self._connection.execute(
            """SELECT * FROM human_decision_requests WHERE project_id=? AND status='PENDING'
               ORDER BY created_at,id LIMIT ?""", (project_id, limit)
        ).fetchall()
        return [_from_row(row) for row in rows]

    def list_for_run(self, project_id: str, run_id: str) -> list[HumanDecisionRequest]:
        rows = self._connection.execute(
            """SELECT * FROM human_decision_requests WHERE project_id=? AND run_id=?
               ORDER BY created_at,id""", (project_id, run_id)
        ).fetchall()
        return [_from_row(row) for row in rows]

    def resolve(
        self, request_id: str, *, approved: bool, resolved_by: str, note: str | None = None,
    ) -> HumanDecisionRequest:
        if not isinstance(approved, bool):
            raise ValueError("approved must be a boolean")
        if not isinstance(resolved_by, str) or not resolved_by.strip():
            raise ValueError("resolved_by is required")
        if note is not None and not isinstance(note, str):
            raise ValueError("resolution note must be a string")
        now, status = _now(), "APPROVED" if approved else "REJECTED"
        with self._connection:
            request = self.get(request_id)
            if request is None:
                raise ValueError("Human decision request not found")
            if request.status != "PENDING":
                raise ValueError("Human decision request is already resolved")
            updated = self._connection.execute(
                """UPDATE human_decision_requests SET status=?,updated_at=?,resolved_at=?,
                   resolved_by=?,resolution_note=? WHERE id=? AND status='PENDING'""",
                (status, now, now, resolved_by, note.strip() if note else None, request_id),
            )
            if updated.rowcount != 1:
                raise ValueError("Human decision request was resolved concurrently")
            remaining = self._connection.execute(
                """SELECT COUNT(*) FROM human_decision_requests
                   WHERE project_id=? AND run_id=? AND status='PENDING'""",
                (request.project_id, request.run_id),
            ).fetchone()[0]
            if remaining == 0:
                rejected = self._connection.execute(
                    """SELECT 1 FROM human_decision_requests
                       WHERE project_id=? AND run_id=? AND status='REJECTED' LIMIT 1""",
                    (request.project_id, request.run_id),
                ).fetchone() is not None
                next_status = "PAUSED" if rejected else request.resume_status
                self._connection.execute(
                    "UPDATE runs SET status=?,updated_at=? WHERE id=? AND project_id=? AND status='HUMAN_REQUIRED'",
                    (next_status, now, request.run_id, request.project_id),
                )
        result = self.get(request_id)
        assert result is not None
        return result
