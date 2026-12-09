"""Deterministic role definitions and permission policy."""

from dataclasses import dataclass
from enum import StrEnum


class PermissionOutcome(StrEnum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    HUMAN_REQUIRED = "HUMAN_REQUIRED"


@dataclass(frozen=True, slots=True)
class RoleDefinition:
    key: str
    description: str
    capabilities: frozenset[str]


ENGINEER = RoleDefinition(
    "engineer",
    "Engineering participant operating within the approved project scope.",
    frozenset({
        "requirements.analyze",
        "requirements.clarify_request",
        "customer.question",
        "architecture.propose",
        "task.execute_in_scope",
        "result.report",
    }),
)
CUSTOMER = RoleDefinition(
    "customer",
    "Owner/customer simulator limited to source brief and explicit delegation.",
    frozenset({
        "requirements.answer_from_brief",
        "requirements.clarify",
        "delegated_option.choose",
        "result.review_against_brief",
    }),
)
HUMAN_OWNER = RoleDefinition(
    "human_owner",
    "Human project owner with final authority.",
    frozenset({"*"}),
)

ROLE_DEFINITIONS = {r.key: r for r in (ENGINEER, CUSTOMER, HUMAN_OWNER)}

# These actions are never delegated to an AI participant in the MVP.
OWNER_ONLY_ACTIONS = frozenset({
    "project.objective.change",
    "project.scope.change",
    "acceptance_criteria.change",
    "role_permissions.change",
    "external_action.execute",
})

# These require an exact, owner-issued action + scope grant.
DELEGATABLE_SENSITIVE_ACTIONS = frozenset({
    "architecture.baseline.change",
    "budget.change",
    "procurement.approve",
    "safety.requirement.change",
    "delegated_option.choose",
})
