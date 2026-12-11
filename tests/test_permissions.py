import pytest

from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.models.roles import PermissionOutcome
from chatpair.repositories.participants import ParticipantRepository
from chatpair.repositories.projects import ProjectRepository
from chatpair.services.permissions import PermissionManager, RoleManager


def setup_permissions(tmp_path):
    connection = open_database(tmp_path / "permissions.sqlite3")
    apply_migrations(connection)
    project = ProjectRepository(connection).create("Permissions")
    participants = ParticipantRepository(connection)
    engineer = participants.create(project.id, "engineer", "Engineer", "engineer")
    customer = participants.create(project.id, "customer", "Customer", "customer")
    manager = PermissionManager(connection)
    return connection, project, engineer, customer, manager


def test_role_manager_resolves_known_roles_and_rejects_unknown_role(tmp_path):
    connection, project, engineer, customer, manager = setup_permissions(tmp_path)
    try:
        roles = RoleManager(connection)
        assert roles.get_role(engineer.id).key == "engineer"
        assert roles.get_role(customer.id).key == "customer"
        assert {role.key for role in roles.list_roles()} >= {"engineer", "customer", "human_owner"}
        unknown = ParticipantRepository(connection).create(project.id, "unknown", "Unknown", "made_up")
        assert roles.get_role(unknown.id) is None
        unknown_decision = manager.check(
            project_id=project.id, actor_id=unknown.id, action_key="requirements.answer_from_brief"
        )
        assert unknown_decision.outcome == PermissionOutcome.HUMAN_REQUIRED
    finally:
        connection.close()


def test_engineer_can_analyze_and_propose_but_cannot_approve_baseline_change(tmp_path):
    connection, project, engineer, customer, manager = setup_permissions(tmp_path)
    try:
        allowed = manager.check(project_id=project.id, actor_id=engineer.id, action_key="requirements.analyze")
        blocked = manager.check(project_id=project.id, actor_id=engineer.id,
                                action_key="architecture.baseline.change", scope_key="baseline-v2")
        owner_only = manager.check(project_id=project.id, actor_id=engineer.id,
                                   action_key="project.scope.change", scope_key="scope-v2")
        assert allowed.outcome == PermissionOutcome.ALLOW
        assert blocked.outcome == PermissionOutcome.HUMAN_REQUIRED
        assert owner_only.outcome == PermissionOutcome.HUMAN_REQUIRED
    finally:
        connection.close()


def test_customer_can_answer_from_brief_but_cannot_invent_budget_or_approve_scope(tmp_path):
    connection, project, engineer, customer, manager = setup_permissions(tmp_path)
    try:
        answer = manager.check(project_id=project.id, actor_id=customer.id,
                                action_key="requirements.answer_from_brief")
        execute = manager.check(project_id=project.id, actor_id=customer.id,
                                action_key="task.execute_in_scope")
        budget = manager.check(project_id=project.id, actor_id=customer.id,
                               action_key="budget.change", scope_key="budget-500")
        scope = manager.check(project_id=project.id, actor_id=customer.id,
                              action_key="project.scope.change", scope_key="scope-v2")
        assert answer.outcome == PermissionOutcome.ALLOW
        assert execute.outcome == PermissionOutcome.DENY
        assert budget.outcome == PermissionOutcome.HUMAN_REQUIRED
        assert scope.outcome == PermissionOutcome.HUMAN_REQUIRED
    finally:
        connection.close()


def test_sensitive_action_requires_exact_owner_delegation_and_scope_match(tmp_path):
    connection, project, engineer, customer, manager = setup_permissions(tmp_path)
    try:
        before = manager.check(project_id=project.id, actor_id=customer.id,
                               action_key="delegated_option.choose", scope_key="option-set-1")
        grant = manager.grant_permission(
            project_id=project.id, participant_id=customer.id,
            action_key="delegated_option.choose", scope_key="option-set-1",
            granted_by_role="human_owner",
        )
        exact = manager.check(project_id=project.id, actor_id=customer.id,
                              action_key="delegated_option.choose", scope_key="option-set-1")
        other_scope = manager.check(project_id=project.id, actor_id=customer.id,
                                    action_key="delegated_option.choose", scope_key="option-set-2")
        assert before.outcome == PermissionOutcome.HUMAN_REQUIRED
        assert exact.outcome == PermissionOutcome.ALLOW
        assert exact.grant_id == grant.id
        assert other_scope.outcome == PermissionOutcome.HUMAN_REQUIRED
    finally:
        connection.close()


def test_only_human_owner_can_grant_or_revoke_permissions(tmp_path):
    connection, project, engineer, customer, manager = setup_permissions(tmp_path)
    try:
        with pytest.raises(PermissionError, match="Only the human owner"):
            manager.grant_permission(project_id=project.id, participant_id=customer.id,
                                     action_key="budget.change", scope_key="budget-x",
                                     granted_by_role="customer")
        with pytest.raises(PermissionError, match="Only the human owner"):
            manager.revoke_permission(grant_id="not-real", revoked_by_role="engineer")
        with pytest.raises(ValueError, match="reserved to the human owner"):
            manager.grant_permission(project_id=project.id, participant_id=customer.id,
                                     action_key="project.scope.change", scope_key="scope-x",
                                     granted_by_role="human_owner")
    finally:
        connection.close()


def test_revoked_delegation_no_longer_authorizes_action(tmp_path):
    connection, project, engineer, customer, manager = setup_permissions(tmp_path)
    try:
        grant = manager.grant_permission(project_id=project.id, participant_id=customer.id,
                                         action_key="procurement.approve", scope_key="part-A",
                                         granted_by_role="human_owner")
        assert manager.check(project_id=project.id, actor_id=customer.id,
                             action_key="procurement.approve", scope_key="part-A").outcome == PermissionOutcome.ALLOW
        assert manager.revoke_permission(grant_id=grant.id, revoked_by_role="human_owner")
        audit_types = [row[0] for row in connection.execute(
            "SELECT event_type FROM events ORDER BY created_at,id"
        ).fetchall()]
        assert "PERMISSION_GRANTED" in audit_types
        assert "PERMISSION_REVOKED" in audit_types
        assert manager.check(project_id=project.id, actor_id=customer.id,
                             action_key="procurement.approve", scope_key="part-A").outcome == PermissionOutcome.HUMAN_REQUIRED
    finally:
        connection.close()


def test_permission_checks_are_audited_with_rationale(tmp_path):
    connection, project, engineer, customer, manager = setup_permissions(tmp_path)
    try:
        decision = manager.check(project_id=project.id, actor_id=engineer.id,
                                 action_key="architecture.baseline.change", scope_key="baseline-v2",
                                 correlation_id="corr-123")
        event = connection.execute(
            "SELECT * FROM events WHERE event_type='PERMISSION_CHECK' ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        assert event is not None
        assert event["actor_id"] == engineer.id
        assert event["target_id"] == "architecture.baseline.change"
        assert event["outcome"] == decision.outcome.value
        assert event["reason"] == decision.reason
        assert event["correlation_id"] == "corr-123"
    finally:
        connection.close()


def test_disabled_participant_is_denied(tmp_path):
    connection, project, engineer, customer, manager = setup_permissions(tmp_path)
    try:
        connection.execute("UPDATE participants SET enabled=0 WHERE id=?", (customer.id,))
        connection.commit()
        decision = manager.check(project_id=project.id, actor_id=customer.id,
                                 action_key="requirements.answer_from_brief")
        assert decision.outcome == PermissionOutcome.DENY
    finally:
        connection.close()


def test_duplicate_permission_grant_does_not_duplicate_audit_event(tmp_path):
    connection, project, engineer, customer, manager = setup_permissions(tmp_path)
    try:
        args=dict(project_id=project.id,participant_id=customer.id,action_key="procurement.approve",
                  scope_key="part-A",granted_by_role="human_owner")
        first=manager.grant_permission(**args)
        second=manager.grant_permission(**args)
        assert first.id==second.id
        count=connection.execute("SELECT COUNT(*) FROM events WHERE event_type='PERMISSION_GRANTED'").fetchone()[0]
        assert count==1
    finally:
        connection.close()
