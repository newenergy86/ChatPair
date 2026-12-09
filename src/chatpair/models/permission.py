"""Permission grant and evaluation result models."""

from dataclasses import dataclass
from chatpair.models.roles import PermissionOutcome


@dataclass(frozen=True, slots=True)
class PermissionGrant:
    id: str
    project_id: str
    participant_id: str
    action_key: str
    scope_key: str
    granted_by: str
    created_at: str
    revoked_at: str | None


@dataclass(frozen=True, slots=True)
class PermissionDecision:
    outcome: PermissionOutcome
    actor_id: str
    role_key: str
    action_key: str
    scope_key: str | None
    reason: str
    grant_id: str | None = None
    approval_id: str | None = None
