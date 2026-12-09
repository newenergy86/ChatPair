"""Human decision queue and owner resolution workflow."""

import sqlite3

from chatpair.models.decision import HumanDecisionRequest
from chatpair.repositories.decisions import HumanDecisionRepository
from chatpair.repositories.events import EventRepository
from chatpair.repositories.participants import ParticipantRepository
from chatpair.repositories.runs import RunRepository


class HumanDecisionQueue:
    """Persists out-of-authority requests and gates their run until resolution."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._requests = HumanDecisionRepository(connection)
        self._events = EventRepository(connection)
        self._participants = ParticipantRepository(connection)
        self._runs = RunRepository(connection)

    def submit(
        self, *, project_id: str, run_id: str, requester_id: str,
        action_key: str, scope_key: str | None, reason: str,
        context: dict, idempotency_key: str,
    ) -> HumanDecisionRequest:
        participant = self._participants.get(requester_id)
        if participant is None or participant.project_id != project_id:
            raise ValueError("Requester does not belong to this project")
        request, created = self._requests.create(
            project_id=project_id, run_id=run_id, requester_id=requester_id,
            action_key=action_key, scope_key=scope_key, reason=reason,
            context=context, idempotency_key=idempotency_key,
        )
        if created and request.status == "PENDING":
            self._events.record(
                project_id, "HUMAN_DECISION_REQUESTED", run_id=run_id,
                actor_type="participant", actor_id=requester_id,
                target_type="human_decision", target_id=request.id,
                outcome="HUMAN_REQUIRED", reason=reason,
                payload={"action_key": action_key, "scope_key": scope_key,
                         "context": context, "status": request.status},
            )
        return request

    def list_pending(self, project_id: str, limit: int = 100) -> list[HumanDecisionRequest]:
        return self._requests.list_pending(project_id, limit)

    def get(self, request_id: str) -> HumanDecisionRequest | None:
        return self._requests.get(request_id)

    def resolve(
        self, *, request_id: str, approved: bool, resolved_by_role: str,
        note: str | None = None,
    ) -> HumanDecisionRequest:
        # This role must come from the trusted owner-authentication context.
        if resolved_by_role != "human_owner":
            raise PermissionError("Only the authenticated human owner may resolve decisions")
        request = self._requests.resolve(
            request_id, approved=approved, resolved_by=resolved_by_role, note=note
        )
        self._events.record(
            request.project_id, "HUMAN_DECISION_RESOLVED", run_id=request.run_id,
            actor_type="human_owner", actor_id=resolved_by_role,
            target_type="human_decision", target_id=request.id,
            outcome=request.status, reason=note or "Human owner resolved the request",
            payload={"action_key": request.action_key, "scope_key": request.scope_key,
                     "requester_id": request.requester_id, "run_status": self._runs.get(request.run_id).status},
        )
        return request
