import pytest

from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.repositories.participants import ParticipantRepository
from chatpair.repositories.projects import ProjectRepository
from chatpair.repositories.runs import RunRepository
from chatpair.services.decisions import HumanDecisionQueue


def setup_queue(tmp_path, run_status="RUNNING"):
    path = tmp_path / "decisions.sqlite3"
    connection = open_database(path)
    apply_migrations(connection)
    project = ProjectRepository(connection).create("Decision queue")
    participant = ParticipantRepository(connection).create(
        project.id, "engineer", "Engineer", "engineer"
    )
    run = RunRepository(connection).create(project.id)
    connection.execute("UPDATE runs SET status=? WHERE id=?", (run_status, run.id))
    connection.commit()
    return path, connection, project, participant, run, HumanDecisionQueue(connection)


def submit(queue, project, participant, run, key="approval-1"):
    return queue.submit(
        project_id=project.id, run_id=run.id, requester_id=participant.id,
        action_key="architecture.baseline.change", scope_key="baseline-v2",
        reason="The proposed change affects the approved architecture baseline.",
        context={"proposal": "Use revised controller", "impact": "Changes interface assumptions"},
        idempotency_key=key,
    )


def test_submit_persists_request_and_pauses_run(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        request = submit(queue, project, participant, run)
        assert request.status == "PENDING"
        assert request.context["proposal"] == "Use revised controller"
        assert request.requester_id == participant.id
        assert RunRepository(connection).get(run.id).status == "HUMAN_REQUIRED"
        assert queue.list_pending(project.id) == [request]
        event = connection.execute(
            "SELECT * FROM events WHERE event_type='HUMAN_DECISION_REQUESTED'"
        ).fetchone()
        assert event is not None
        assert event["target_id"] == request.id
    finally:
        connection.close()


def test_approval_resolves_request_and_restores_running_state(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        request = submit(queue, project, participant, run)
        resolved = queue.resolve(
            request_id=request.id, approved=True, resolved_by_role="human_owner",
            note="Approved for this specific baseline change.",
        )
        assert resolved.status == "APPROVED"
        assert resolved.resolved_by == "human_owner"
        assert resolved.resolution_note == "Approved for this specific baseline change."
        assert RunRepository(connection).get(run.id).status == "RUNNING"
        assert queue.list_pending(project.id) == []
    finally:
        connection.close()


def test_rejection_leaves_run_paused(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        request = submit(queue, project, participant, run)
        resolved = queue.resolve(
            request_id=request.id, approved=False, resolved_by_role="human_owner",
            note="The change is not acceptable.",
        )
        assert resolved.status == "REJECTED"
        assert RunRepository(connection).get(run.id).status == "PAUSED"
    finally:
        connection.close()


def test_only_authenticated_human_owner_role_can_resolve(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        request = submit(queue, project, participant, run)
        with pytest.raises(PermissionError, match="authenticated human owner"):
            queue.resolve(request_id=request.id, approved=True, resolved_by_role="customer")
        assert queue.get(request.id).status == "PENDING"
        assert RunRepository(connection).get(run.id).status == "HUMAN_REQUIRED"
    finally:
        connection.close()


def test_duplicate_idempotency_key_returns_same_request(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        first = submit(queue, project, participant, run)
        second = submit(queue, project, participant, run)
        assert second.id == first.id
        assert len(queue.list_pending(project.id)) == 1
    finally:
        connection.close()


def test_idempotency_key_cannot_be_reused_for_different_request(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        submit(queue, project, participant, run)
        with pytest.raises(ValueError, match="different decision request"):
            queue.submit(
                project_id=project.id, run_id=run.id, requester_id=participant.id,
                action_key="budget.change", scope_key="budget-v2", reason="Different action",
                context={}, idempotency_key="approval-1",
            )
    finally:
        connection.close()


def test_multiple_pending_requests_keep_run_gated_until_all_resolved(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        first = submit(queue, project, participant, run, "approval-1")
        second = submit(queue, project, participant, run, "approval-2")
        queue.resolve(request_id=first.id, approved=True, resolved_by_role="human_owner")
        assert RunRepository(connection).get(run.id).status == "HUMAN_REQUIRED"
        queue.resolve(request_id=second.id, approved=True, resolved_by_role="human_owner")
        assert RunRepository(connection).get(run.id).status == "RUNNING"
    finally:
        connection.close()


def test_any_rejection_keeps_run_paused_after_last_pending_request(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        first = submit(queue, project, participant, run, "approval-1")
        second = submit(queue, project, participant, run, "approval-2")
        queue.resolve(request_id=first.id, approved=False, resolved_by_role="human_owner")
        queue.resolve(request_id=second.id, approved=True, resolved_by_role="human_owner")
        assert RunRepository(connection).get(run.id).status == "PAUSED"
    finally:
        connection.close()


def test_paused_run_returns_to_paused_after_approval(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path, "PAUSED")
    try:
        request = submit(queue, project, participant, run)
        queue.resolve(request_id=request.id, approved=True, resolved_by_role="human_owner")
        assert RunRepository(connection).get(run.id).status == "PAUSED"
    finally:
        connection.close()


def test_resolved_request_cannot_be_resolved_again(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        request = submit(queue, project, participant, run)
        queue.resolve(request_id=request.id, approved=True, resolved_by_role="human_owner")
        with pytest.raises(ValueError, match="already resolved"):
            queue.resolve(request_id=request.id, approved=False, resolved_by_role="human_owner")
    finally:
        connection.close()


def test_queue_and_run_state_survive_database_reopen(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    request = submit(queue, project, participant, run)
    connection.close()

    reopened = open_database(path)
    try:
        apply_migrations(reopened)
        recovered_queue = HumanDecisionQueue(reopened)
        recovered = recovered_queue.get(request.id)
        assert recovered == request
        assert recovered_queue.list_pending(project.id) == [request]
        assert RunRepository(reopened).get(run.id).status == "HUMAN_REQUIRED"
    finally:
        reopened.close()


def test_request_requires_active_or_paused_run(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path, "CREATED")
    try:
        with pytest.raises(ValueError, match="Cannot request a human decision"):
            submit(queue, project, participant, run)
        assert RunRepository(connection).get(run.id).status == "CREATED"
    finally:
        connection.close()


def test_approved_decision_is_consumed_once_by_permission_check(tmp_path):
    from chatpair.models.roles import PermissionOutcome
    from chatpair.services.permissions import PermissionManager

    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        request = submit(queue, project, participant, run)
        queue.resolve(request_id=request.id, approved=True, resolved_by_role="human_owner")
        manager = PermissionManager(connection)
        first = manager.check(
            project_id=project.id, actor_id=participant.id,
            action_key="architecture.baseline.change", scope_key="baseline-v2",
            run_id=run.id,
        )
        second = manager.check(
            project_id=project.id, actor_id=participant.id,
            action_key="architecture.baseline.change", scope_key="baseline-v2",
            run_id=run.id,
        )
        assert first.outcome == PermissionOutcome.ALLOW
        assert first.approval_id == request.id
        assert second.outcome == PermissionOutcome.HUMAN_REQUIRED
        assert queue.get(request.id).consumed_at is not None
    finally:
        connection.close()


def test_approved_decision_cannot_authorize_different_scope_or_actor(tmp_path):
    from chatpair.models.roles import PermissionOutcome
    from chatpair.services.permissions import PermissionManager

    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    other = ParticipantRepository(connection).create(project.id, "other", "Other", "engineer")
    try:
        request = submit(queue, project, participant, run)
        queue.resolve(request_id=request.id, approved=True, resolved_by_role="human_owner")
        manager = PermissionManager(connection)
        wrong_scope = manager.check(
            project_id=project.id, actor_id=participant.id,
            action_key="architecture.baseline.change", scope_key="baseline-v3", run_id=run.id,
        )
        wrong_actor = manager.check(
            project_id=project.id, actor_id=other.id,
            action_key="architecture.baseline.change", scope_key="baseline-v2", run_id=run.id,
        )
        assert wrong_scope.outcome == PermissionOutcome.HUMAN_REQUIRED
        assert wrong_actor.outcome == PermissionOutcome.HUMAN_REQUIRED
        assert queue.get(request.id).consumed_at is None
    finally:
        connection.close()


def test_duplicate_submission_does_not_duplicate_audit_event(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        first = submit(queue, project, participant, run)
        second = submit(queue, project, participant, run)
        assert first.id == second.id
        count = connection.execute(
            "SELECT COUNT(*) FROM events WHERE event_type='HUMAN_DECISION_REQUESTED'"
        ).fetchone()[0]
        assert count == 1
    finally:
        connection.close()


def test_resolution_is_audited_with_decision_and_run_state(tmp_path):
    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        request = submit(queue, project, participant, run)
        queue.resolve(request_id=request.id, approved=False, resolved_by_role="human_owner", note="Rejected")
        event = connection.execute(
            "SELECT * FROM events WHERE event_type='HUMAN_DECISION_RESOLVED' ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        assert event is not None
        assert event["actor_type"] == "human_owner"
        assert event["target_id"] == request.id
        assert event["outcome"] == "REJECTED"
        assert event["reason"] == "Rejected"
        assert RunRepository(connection).get(run.id).status == "PAUSED"
    finally:
        connection.close()


def test_approved_request_cannot_be_consumed_while_another_request_keeps_run_gated(tmp_path):
    from chatpair.models.roles import PermissionOutcome
    from chatpair.services.permissions import PermissionManager

    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        first = submit(queue, project, participant, run, "approval-1")
        second = submit(queue, project, participant, run, "approval-2")
        queue.resolve(request_id=first.id, approved=True, resolved_by_role="human_owner")
        manager = PermissionManager(connection)
        gated = manager.check(
            project_id=project.id, actor_id=participant.id,
            action_key="architecture.baseline.change", scope_key="baseline-v2", run_id=run.id,
        )
        assert gated.outcome == PermissionOutcome.HUMAN_REQUIRED
        assert queue.get(first.id).consumed_at is None
        queue.resolve(request_id=second.id, approved=True, resolved_by_role="human_owner")
        allowed = manager.check(
            project_id=project.id, actor_id=participant.id,
            action_key="architecture.baseline.change", scope_key="baseline-v2", run_id=run.id,
        )
        assert allowed.outcome == PermissionOutcome.ALLOW
        assert allowed.approval_id == first.id
    finally:
        connection.close()


def test_owner_approval_can_authorize_an_owner_only_action_once(tmp_path):
    from chatpair.models.roles import PermissionOutcome
    from chatpair.services.permissions import PermissionManager

    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        request = queue.submit(
            project_id=project.id, run_id=run.id, requester_id=participant.id,
            action_key="project.scope.change", scope_key="scope-v2",
            reason="A scope change is requested.", context={"change": "add subsystem"},
            idempotency_key="scope-change-1",
        )
        queue.resolve(request_id=request.id, approved=True, resolved_by_role="human_owner")
        decision = PermissionManager(connection).check(
            project_id=project.id, actor_id=participant.id,
            action_key="project.scope.change", scope_key="scope-v2", run_id=run.id,
        )
        assert decision.outcome == PermissionOutcome.ALLOW
        assert decision.approval_id == request.id
    finally:
        connection.close()


def test_approved_decision_waits_for_explicit_resume_of_previously_paused_run(tmp_path):
    from chatpair.models.roles import PermissionOutcome
    from chatpair.services.permissions import PermissionManager

    path, connection, project, participant, run, queue = setup_queue(tmp_path, "PAUSED")
    try:
        request = submit(queue, project, participant, run)
        queue.resolve(request_id=request.id, approved=True, resolved_by_role="human_owner")
        decision = PermissionManager(connection).check(
            project_id=project.id, actor_id=participant.id,
            action_key="architecture.baseline.change", scope_key="baseline-v2", run_id=run.id,
        )
        assert decision.outcome == PermissionOutcome.HUMAN_REQUIRED
        assert queue.get(request.id).consumed_at is None
        assert RunRepository(connection).get(run.id).status == "PAUSED"
    finally:
        connection.close()


def test_approved_decision_cannot_be_consumed_by_another_run(tmp_path):
    from chatpair.models.roles import PermissionOutcome
    from chatpair.services.permissions import PermissionManager

    path, connection, project, participant, run, queue = setup_queue(tmp_path)
    try:
        request = submit(queue, project, participant, run)
        queue.resolve(request_id=request.id, approved=True, resolved_by_role="human_owner")
        other_run = RunRepository(connection).create(project.id)
        connection.execute("UPDATE runs SET status='RUNNING' WHERE id=?", (other_run.id,))
        connection.commit()
        decision = PermissionManager(connection).check(
            project_id=project.id, actor_id=participant.id,
            action_key="architecture.baseline.change", scope_key="baseline-v2",
            run_id=other_run.id,
        )
        assert decision.outcome == PermissionOutcome.HUMAN_REQUIRED
        assert queue.get(request.id).consumed_at is None
    finally:
        connection.close()
