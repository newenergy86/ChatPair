"""Core role resolution and deterministic permission enforcement."""

import sqlite3

from chatpair.models.permission import PermissionDecision, PermissionGrant
from chatpair.models.roles import (
    DELEGATABLE_SENSITIVE_ACTIONS, HUMAN_OWNER, OWNER_ONLY_ACTIONS,
    PermissionOutcome, ROLE_DEFINITIONS, RoleDefinition,
)
from chatpair.repositories.decisions import HumanDecisionRepository
from chatpair.repositories.events import EventRepository
from chatpair.repositories.participants import ParticipantRepository
from chatpair.repositories.permissions import PermissionGrantRepository


class RoleManager:
    """Resolves persisted participants to the closed, code-defined role catalog."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._participants = ParticipantRepository(connection)

    def get_role(self, participant_id: str) -> RoleDefinition | None:
        participant = self._participants.get(participant_id)
        if participant is None:
            return None
        return ROLE_DEFINITIONS.get(participant.role_key.strip().lower())

    def list_roles(self) -> tuple[RoleDefinition, ...]:
        return tuple(ROLE_DEFINITIONS.values())


class PermissionManager:
    """Evaluates role capabilities and exact owner-issued delegations.

    No grant is inferred from a prompt, message, or model-generated assertion.
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._roles = RoleManager(connection)
        self._grants = PermissionGrantRepository(connection)
        self._decisions = HumanDecisionRepository(connection)
        self._events = EventRepository(connection)
        self._participants = ParticipantRepository(connection)

    def grant_permission(
        self, *, project_id: str, participant_id: str, action_key: str,
        scope_key: str, granted_by_role: str,
    ) -> PermissionGrant:
        # This role value must come from the trusted application/authentication
        # context, never from participant-generated content or an untrusted client field.
        if granted_by_role != HUMAN_OWNER.key:
            raise PermissionError("Only the human owner may grant permissions")
        participant = self._participants.get(participant_id)
        if participant is None or participant.project_id != project_id:
            raise ValueError("Participant does not belong to this project")
        if action_key in OWNER_ONLY_ACTIONS:
            raise ValueError("This action is reserved to the human owner and cannot be delegated")
        if action_key not in DELEGATABLE_SENSITIVE_ACTIONS:
            raise ValueError("Only catalogued sensitive actions can receive explicit delegation")
        existing = self._grants.find_active(project_id, participant_id, action_key, scope_key)
        if existing is not None:
            return existing
        grant = self._grants.grant(project_id, participant_id, action_key, scope_key, granted_by_role)
        self._events.record(
            project_id, "PERMISSION_GRANTED", actor_type="human_owner", actor_id=granted_by_role,
            target_type="participant", target_id=participant_id, outcome="ALLOW",
            reason="Human owner issued an explicit scoped delegation",
            payload={"action_key": action_key, "scope_key": scope_key, "grant_id": grant.id},
        )
        return grant

    def revoke_permission(self, *, grant_id: str, revoked_by_role: str) -> bool:
        # The caller must supply the authenticated application principal here.
        if revoked_by_role != HUMAN_OWNER.key:
            raise PermissionError("Only the human owner may revoke permissions")
        grant = self._grants.get(grant_id)
        if grant is None or not self._grants.revoke(grant_id):
            return False
        self._events.record(
            grant.project_id, "PERMISSION_REVOKED", actor_type="human_owner", actor_id=revoked_by_role,
            target_type="permission_grant", target_id=grant_id, outcome="REVOKED",
            reason="Human owner revoked an explicit scoped delegation",
            payload={"participant_id": grant.participant_id, "action_key": grant.action_key,
                     "scope_key": grant.scope_key, "grant_id": grant_id},
        )
        return True

    def check(
        self, *, project_id: str, actor_id: str, action_key: str,
        scope_key: str | None = None, run_id: str | None = None,
        correlation_id: str | None = None,
    ) -> PermissionDecision:
        participant = self._participants.get(actor_id)
        if participant is None or participant.project_id != project_id:
            decision = self._decision(PermissionOutcome.DENY, actor_id, "unknown", action_key, scope_key,
                                      "Actor is not a participant in this project")
        elif not participant.enabled:
            decision = self._decision(PermissionOutcome.DENY, actor_id, participant.role_key, action_key,
                                      scope_key, "Participant is disabled")
        else:
            role = self._roles.get_role(actor_id)
            if role is None:
                decision = self._decision(PermissionOutcome.HUMAN_REQUIRED, actor_id, participant.role_key,
                                          action_key, scope_key, "Unknown role has no implicit authority")
            elif action_key in OWNER_ONLY_ACTIONS:
                decision = self._decision(PermissionOutcome.HUMAN_REQUIRED, actor_id, role.key, action_key,
                                          scope_key, "This action requires the human owner")
            elif action_key in DELEGATABLE_SENSITIVE_ACTIONS:
                grant = self._grants.find_active(project_id, actor_id, action_key, scope_key or "") if scope_key else None
                if grant is not None:
                    decision = self._decision(PermissionOutcome.ALLOW, actor_id, role.key, action_key,
                                              scope_key, "Exact owner-issued delegation is active", grant.id)
                else:
                    decision = self._decision(PermissionOutcome.HUMAN_REQUIRED, actor_id, role.key, action_key,
                                              scope_key, "Sensitive action requires an exact owner-issued delegation")
            elif action_key in role.capabilities:
                decision = self._decision(PermissionOutcome.ALLOW, actor_id, role.key, action_key,
                                          scope_key, "Action is within the role capability set")
            else:
                decision = self._decision(PermissionOutcome.DENY, actor_id, role.key, action_key,
                                          scope_key, "Action is not permitted for this role")

        if decision.outcome == PermissionOutcome.HUMAN_REQUIRED and run_id is not None:
            approval = self._decisions.consume_approved(
                project_id=project_id, run_id=run_id, requester_id=actor_id,
                action_key=action_key, scope_key=scope_key,
            )
            if approval is not None:
                decision = PermissionDecision(
                    PermissionOutcome.ALLOW, actor_id, decision.role_key, action_key,
                    scope_key, "One-time approval from the human decision queue was consumed",
                    approval_id=approval.id,
                )

        self._events.record(
            project_id, "PERMISSION_CHECK", run_id=run_id,
            actor_type="participant", actor_id=actor_id,
            target_type="permission", target_id=action_key,
            outcome=decision.outcome.value, reason=decision.reason,
            correlation_id=correlation_id,
            payload={"scope_key": scope_key, "role_key": decision.role_key,
                     "grant_id": decision.grant_id, "approval_id": decision.approval_id},
        )
        return decision

    @staticmethod
    def _decision(
        outcome: PermissionOutcome, actor_id: str, role_key: str, action_key: str,
        scope_key: str | None, reason: str, grant_id: str | None = None,
    ) -> PermissionDecision:
        return PermissionDecision(outcome, actor_id, role_key, action_key, scope_key, reason, grant_id)
