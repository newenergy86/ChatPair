import sqlite3

import pytest

from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.repositories.participants import ParticipantRepository
from chatpair.repositories.projects import ProjectRepository
from chatpair.repositories.runs import RunRepository
from chatpair.services.state import StateManager
from chatpair.services.workflow import WorkflowEngine


def definition(*, approval=False, required_inputs=None):
    return [
        {
            "key": "design", "name": "Design", "objective": "Produce and validate the design",
            "required_inputs": required_inputs or [], "allowed_next_stage_keys": ["build"],
            "requires_human_approval": approval,
            "tasks": [{
                "key": "spec", "title": "Prepare specification", "description": "Write a testable spec",
                "acceptance_criteria": [
                    {"key": "document", "description": "Specification document exists"},
                    {"key": "checks", "description": "Acceptance checks are defined"},
                ],
            }],
        },
        {
            "key": "build", "name": "Build", "objective": "Implement the approved design",
            "required_inputs": [], "allowed_next_stage_keys": [], "requires_human_approval": False,
            "tasks": [{
                "key": "implementation", "title": "Implement design",
                "acceptance_criteria": [{"key": "tests", "description": "Automated tests pass"}],
            }],
        },
    ]


def setup(tmp_path, *, approval=False, required_inputs=None):
    path = tmp_path / "workflow.sqlite3"
    connection = open_database(path)
    apply_migrations(connection)
    project = ProjectRepository(connection).create("Workflow project")
    engineer = ParticipantRepository(connection).create(project.id, "engineer", "Engineer", "engineer")
    customer = ParticipantRepository(connection).create(project.id, "customer", "Customer", "customer")
    run = RunRepository(connection).create(project.id)
    states = StateManager(connection)
    states.transition(run.id, "INITIALIZING", reason="Initialize run")
    engine = WorkflowEngine(connection)
    stages = engine.configure(project_id=project.id, run_id=run.id,
                              stages=definition(approval=approval, required_inputs=required_inputs))
    states.transition(run.id, "RUNNING", reason="Start workflow run")
    active = engine.start(run_id=run.id)
    return connection, project, engineer, customer, run, engine, stages, active


def complete_task(engine, task, participant, *, criterion_indexes=None):
    task = engine.start_task(task_id=task.id, actor_id=participant.id)
    criteria = engine.repo.list_criteria(task.id)
    indexes = criterion_indexes if criterion_indexes is not None else range(len(criteria))
    evidence = []
    for index in indexes:
        evidence.append(engine.submit_evidence(task_id=task.id, criterion_id=criteria[index].id,
            submitted_by=participant.id, evidence_type="test_result", content=f"Evidence for {criteria[index].criterion_key}"))
    return task, evidence


def test_configure_persists_workflow_and_criteria(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path)
    assert len(stages) == 2
    assert stages[0].status == "PENDING"  # configure persists the plan without activating it
    assert active.status == "ACTIVE"
    assert stages[1].status == "PENDING"
    tasks = engine.repo.list_tasks(stages[0].id)
    assert tasks[0].status == "READY"
    assert [c.criterion_key for c in engine.repo.list_criteria(tasks[0].id)] == ["document", "checks"]
    connection.close()


def test_workflow_requires_inputs_before_task_can_start(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path, required_inputs=["approved_brief"])
    task = engine.repo.list_tasks(active.id)[0]
    with pytest.raises(ValueError, match="missing required input"):
        engine.start_task(task_id=task.id, actor_id=engineer.id)
    engine.supply_stage_input(stage_id=active.id, input_key="approved_brief", content="Owner brief v1", supplied_by=customer.id)
    assert engine.start_task(task_id=task.id, actor_id=engineer.id).status == "IN_PROGRESS"


def test_only_assigned_participant_can_start_and_submit_evidence(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path)
    task = engine.repo.list_tasks(active.id)[0]
    # Assign engineer explicitly using the project-scoped FK.
    connection.execute("UPDATE workflow_tasks SET assigned_participant_id=? WHERE id=?", (engineer.id, task.id)); connection.commit()
    with pytest.raises(PermissionError, match="assigned"):
        engine.start_task(task_id=task.id, actor_id=customer.id)
    started = engine.start_task(task_id=task.id, actor_id=engineer.id)
    criterion = engine.repo.list_criteria(task.id)[0]
    with pytest.raises(PermissionError, match="assigned"):
        engine.submit_evidence(task_id=task.id, criterion_id=criterion.id, submitted_by=customer.id,
                               evidence_type="text", content="Not assigned")
    assert started.status == "IN_PROGRESS"


def test_missing_or_unverified_acceptance_evidence_blocks_stage_advance(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path)
    task = engine.repo.list_tasks(active.id)[0]
    task, evidence = complete_task(engine, task, engineer, criterion_indexes=[0])
    with pytest.raises(ValueError, match="incomplete task"):
        engine.advance_stage(stage_id=active.id)
    engine.verify_evidence(evidence_id=evidence[0].id, accepted=True, verified_by_role="human_owner", note="Verified")
    assert engine.repo.get_task(task.id).status == "IN_PROGRESS"
    with pytest.raises(ValueError, match="incomplete task"):
        engine.advance_stage(stage_id=active.id)


def test_owner_verification_completes_task_and_advances_stage(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path)
    task = engine.repo.list_tasks(active.id)[0]
    _, evidence = complete_task(engine, task, engineer)
    with pytest.raises(PermissionError, match="human owner"):
        engine.verify_evidence(evidence_id=evidence[0].id, accepted=True, verified_by_role="engineer", note="Looks fine")
    for item in evidence:
        engine.verify_evidence(evidence_id=item.id, accepted=True, verified_by_role="human_owner", note="Evidence verified")
    assert engine.repo.get_task(task.id).status == "COMPLETED"
    completed = engine.advance_stage(stage_id=active.id)
    assert completed.status == "COMPLETED"
    assert engine.repo.get_stage(stages[1].id).status == "ACTIVE"
    next_task = engine.repo.list_tasks(stages[1].id)[0]
    assert next_task.status == "READY"


def test_final_stage_completion_completes_run(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path)
    task = engine.repo.list_tasks(active.id)[0]
    _, evidence = complete_task(engine, task, engineer)
    for item in evidence:
        engine.verify_evidence(evidence_id=item.id, accepted=True, verified_by_role="human_owner", note="Verified")
    engine.advance_stage(stage_id=active.id)
    final_stage = engine.repo.get_stage(stages[1].id)
    final_task = engine.repo.list_tasks(final_stage.id)[0]
    _, final_evidence = complete_task(engine, final_task, engineer)
    engine.verify_evidence(evidence_id=final_evidence[0].id, accepted=True, verified_by_role="human_owner", note="Tests pass")
    engine.advance_stage(stage_id=final_stage.id)
    assert RunRepository(connection).get(run.id).status == "COMPLETED"


def test_rejected_evidence_returns_task_to_rework(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path)
    task = engine.repo.list_tasks(active.id)[0]
    _, evidence = complete_task(engine, task, engineer, criterion_indexes=[0])
    _, task = engine.verify_evidence(evidence_id=evidence[0].id, accepted=False,
                                     verified_by_role="human_owner", note="Evidence does not prove criterion")
    assert task.status == "REWORK"
    restarted = engine.start_task(task_id=task.id, actor_id=engineer.id)
    assert restarted.status == "IN_PROGRESS"
    criteria = engine.repo.list_criteria(task.id)
    replacement = engine.submit_evidence(task_id=task.id, criterion_id=criteria[0].id,
        submitted_by=engineer.id, evidence_type="commit", content="Commit abc123")
    engine.verify_evidence(evidence_id=replacement.id, accepted=True, verified_by_role="human_owner", note="Replacement verified")
    assert engine.repo.get_task(task.id).status == "IN_PROGRESS"  # second required criterion still missing


def test_stage_approval_gate_uses_human_decision_queue(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path, approval=True)
    task = engine.repo.list_tasks(active.id)[0]
    _, evidence = complete_task(engine, task, engineer)
    for item in evidence:
        engine.verify_evidence(evidence_id=item.id, accepted=True, verified_by_role="human_owner", note="Verified")
    request = engine.request_stage_approval(stage_id=active.id, requester_id=engineer.id)
    assert request.action_key == "workflow.stage.complete"
    assert RunRepository(connection).get(run.id).status == "HUMAN_REQUIRED"
    assert engine.repo.get_stage(active.id).status == "AWAITING_APPROVAL"
    completed = engine.resolve_stage_approval(stage_id=active.id, approved=True,
        resolved_by_role="human_owner", note="Stage accepted")
    assert completed.status == "COMPLETED"
    assert RunRepository(connection).get(run.id).status == "RUNNING"
    assert engine.repo.get_stage(stages[1].id).status == "ACTIVE"


def test_rejected_stage_approval_blocks_stage_and_pauses_run(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path, approval=True)
    task = engine.repo.list_tasks(active.id)[0]
    _, evidence = complete_task(engine, task, engineer)
    for item in evidence:
        engine.verify_evidence(evidence_id=item.id, accepted=True, verified_by_role="human_owner", note="Verified")
    engine.request_stage_approval(stage_id=active.id, requester_id=engineer.id)
    blocked = engine.resolve_stage_approval(stage_id=active.id, approved=False,
        resolved_by_role="human_owner", note="Needs revision")
    assert blocked.status == "ACTIVE"
    assert RunRepository(connection).get(run.id).status == "PAUSED"
    returned = engine.return_task_for_rework(task_id=task.id, requested_by_role="human_owner", reason="Revise")
    assert returned.status == "REWORK"


def test_duplicate_stage_approval_request_is_idempotent(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path, approval=True)
    task = engine.repo.list_tasks(active.id)[0]
    _, evidence = complete_task(engine, task, engineer)
    for item in evidence:
        engine.verify_evidence(evidence_id=item.id, accepted=True, verified_by_role="human_owner", note="Verified")
    first = engine.request_stage_approval(stage_id=active.id, requester_id=engineer.id)
    second = engine.request_stage_approval(stage_id=active.id, requester_id=engineer.id)
    assert first.id == second.id
    assert connection.execute("SELECT COUNT(*) FROM human_decision_requests WHERE run_id=?", (run.id,)).fetchone()[0] == 1


def test_invalid_workflow_definitions_are_rejected_without_partial_writes(tmp_path):
    path = tmp_path / "invalid.sqlite3"
    connection = open_database(path); apply_migrations(connection)
    project = ProjectRepository(connection).create("Invalid")
    run = RunRepository(connection).create(project.id)
    engine = WorkflowEngine(connection)
    bad = [{"key":"only","name":"Only","objective":"No tasks","tasks":[]}]
    with pytest.raises(ValueError, match="at least one task"):
        engine.configure(project_id=project.id,run_id=run.id,stages=bad)
    assert connection.execute("SELECT COUNT(*) FROM workflow_stages").fetchone()[0] == 0


def test_workflow_configuration_is_single_use_and_only_before_run_start(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path)
    with pytest.raises(ValueError, match="before the run starts"):
        engine.configure(project_id=project.id,run_id=run.id,stages=definition())
    another_configurable = RunRepository(connection).create(project.id)
    StateManager(connection).transition(another_configurable.id,"INITIALIZING",reason="Init")
    engine.configure(project_id=project.id,run_id=another_configurable.id,stages=definition())
    with pytest.raises(ValueError, match="already configured"):
        engine.configure(project_id=project.id,run_id=another_configurable.id,stages=definition())
    another = RunRepository(connection).create(project.id)
    StateManager(connection).transition(another.id,"INITIALIZING",reason="Init")
    StateManager(connection).transition(another.id,"RUNNING",reason="Run")
    with pytest.raises(ValueError,match="before the run starts"):
        engine.configure(project_id=project.id,run_id=another.id,stages=definition())


def test_stage_transition_must_follow_declared_next_stage(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path)
    bad = definition()
    bad[0]["allowed_next_stage_keys"] = ["not-a-stage"]
    another = RunRepository(connection).create(project.id)
    StateManager(connection).transition(another.id,"INITIALIZING",reason="Init")
    with pytest.raises(ValueError, match="immediate next stage"):
        engine.configure(project_id=project.id,run_id=another.id,stages=bad)


def test_owner_can_return_completed_task_for_rework_and_resubmit_stage_approval(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path, approval=True)
    task = engine.repo.list_tasks(active.id)[0]
    _, evidence = complete_task(engine, task, engineer)
    for item in evidence:
        engine.verify_evidence(evidence_id=item.id, accepted=True, verified_by_role="human_owner", note="Verified")
    first = engine.request_stage_approval(stage_id=active.id, requester_id=engineer.id)
    engine.resolve_stage_approval(stage_id=active.id, approved=False, resolved_by_role="human_owner", note="Needs another pass")
    assert engine.repo.get_stage(active.id).status == "ACTIVE"
    StateManager(connection).resume(run.id, reason="Owner resumes after approval rejection")
    rework = engine.return_task_for_rework(task_id=task.id, requested_by_role="human_owner", reason="Correct the design evidence")
    assert rework.status == "REWORK"
    assert all(item.status == "SUPERSEDED" for item in engine.repo.list_evidence(task.id))
    engine.start_task(task_id=task.id, actor_id=engineer.id)
    criteria = engine.repo.list_criteria(task.id)
    new_evidence = [engine.submit_evidence(task_id=task.id,criterion_id=c.id,submitted_by=engineer.id,evidence_type="text",content=f"Revised: {c.criterion_key}") for c in criteria]
    for item in new_evidence:
        engine.verify_evidence(evidence_id=item.id,accepted=True,verified_by_role="human_owner",note="Revised evidence accepted")
    second = engine.request_stage_approval(stage_id=active.id, requester_id=engineer.id)
    assert second.id != first.id
    assert second.status == "PENDING"


def test_stage_approval_waits_for_other_pending_human_decisions(tmp_path):
    from chatpair.services.decisions import HumanDecisionQueue
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path, approval=True)
    task = engine.repo.list_tasks(active.id)[0]
    _, evidence = complete_task(engine, task, engineer)
    for item in evidence:
        engine.verify_evidence(evidence_id=item.id,accepted=True,verified_by_role="human_owner",note="Verified")
    stage_request = engine.request_stage_approval(stage_id=active.id,requester_id=engineer.id)
    other = HumanDecisionQueue(connection).submit(project_id=project.id,run_id=run.id,requester_id=customer.id,
        action_key="requirements.choice",scope_key="choice-1",reason="Need a separate owner decision",
        context={},idempotency_key="separate-decision")
    still_gated = engine.resolve_stage_approval(stage_id=active.id,approved=True,resolved_by_role="human_owner",note="Approved")
    assert still_gated.status == "AWAITING_APPROVAL"
    assert RunRepository(connection).get(run.id).status == "HUMAN_REQUIRED"
    HumanDecisionQueue(connection).resolve(request_id=other.id,approved=True,resolved_by_role="human_owner")
    assert RunRepository(connection).get(run.id).status == "RUNNING"
    completed = engine.finalize_approved_stage(stage_id=active.id)
    assert completed.status == "COMPLETED"


def test_workflow_and_evidence_survive_database_reopen(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path)
    task = engine.repo.list_tasks(active.id)[0]
    _, evidence = complete_task(engine,task,engineer,criterion_indexes=[0])
    connection.commit()
    path=connection.execute("PRAGMA database_list").fetchone()[2]
    connection.close()
    reopened=open_database(path); apply_migrations(reopened)
    recovered=WorkflowEngine(reopened)
    assert recovered.repo.get_stage(active.id).status == "ACTIVE"
    assert recovered.repo.get_task(task.id).status == "IN_PROGRESS"
    assert recovered.repo.get_evidence(evidence[0].id).status == "SUBMITTED"
    reopened.close()


def test_required_criteria_and_linear_transition_rules_are_validated(tmp_path):
    path=tmp_path/"definition.sqlite3"; connection=open_database(path); apply_migrations(connection)
    project=ProjectRepository(connection).create("Definition checks"); run=RunRepository(connection).create(project.id)
    StateManager(connection).transition(run.id,"INITIALIZING",reason="Init")
    engine=WorkflowEngine(connection)
    invalid=definition(); invalid[0]["tasks"][0]["acceptance_criteria"]=[{"key":"optional","description":"Optional","required":False}]
    with pytest.raises(ValueError,match="at least one required"):
        engine.configure(project_id=project.id,run_id=run.id,stages=invalid)
    assert connection.execute("SELECT COUNT(*) FROM workflow_stages WHERE run_id=?",(run.id,)).fetchone()[0]==0


def test_paused_run_blocks_task_execution_and_stage_advance(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path)
    task = engine.repo.list_tasks(active.id)[0]
    StateManager(connection).pause(run.id, reason="Pause workflow")
    with pytest.raises(ValueError, match="Cannot start tasks while run is PAUSED"):
        engine.start_task(task_id=task.id, actor_id=engineer.id)
    with pytest.raises(ValueError, match="Cannot advance workflow stages while run is PAUSED"):
        engine.advance_stage(stage_id=active.id)


def test_evidence_audit_identifies_human_owner_actor(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path)
    task = engine.repo.list_tasks(active.id)[0]
    _, evidence = complete_task(engine, task, engineer, criterion_indexes=[0])
    engine.verify_evidence(evidence_id=evidence[0].id, accepted=True, verified_by_role="human_owner", note="Verified")
    event = connection.execute("SELECT actor_type,actor_id,outcome FROM events WHERE event_type='TASK_EVIDENCE_VERIFIED'").fetchone()
    assert tuple(event) == ("human_owner", "human_owner", "ACCEPTED")


def test_customer_role_cannot_execute_or_submit_engineering_tasks(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path)
    task = engine.repo.list_tasks(active.id)[0]
    with pytest.raises(PermissionError, match="cannot execute workflow tasks"):
        engine.start_task(task_id=task.id, actor_id=customer.id)
    criterion = engine.repo.list_criteria(task.id)[0]
    with pytest.raises(PermissionError, match="cannot submit engineering evidence"):
        engine.submit_evidence(task_id=task.id,criterion_id=criterion.id,submitted_by=customer.id,
                               evidence_type="text",content="Customer cannot claim implementation")


def test_configuration_rejects_customer_as_engineering_task_assignee(tmp_path):
    path=tmp_path/"assignment.sqlite3"; connection=open_database(path); apply_migrations(connection)
    project=ProjectRepository(connection).create("Assignment policy")
    customer=ParticipantRepository(connection).create(project.id,"customer","Customer","customer")
    run=RunRepository(connection).create(project.id); StateManager(connection).transition(run.id,"INITIALIZING",reason="Init")
    stages=definition(); stages[0]["tasks"][0]["assigned_participant_id"]=customer.id
    with pytest.raises(ValueError,match="allowed to execute engineering tasks"):
        WorkflowEngine(connection).configure(project_id=project.id,run_id=run.id,stages=stages)
    assert connection.execute("SELECT COUNT(*) FROM workflow_stages WHERE run_id=?",(run.id,)).fetchone()[0]==0


def test_stage_approval_cannot_be_bypassed_by_direct_advance(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path, approval=True)
    task = engine.repo.list_tasks(active.id)[0]
    _, evidence = complete_task(engine, task, engineer)
    for item in evidence:
        engine.verify_evidence(evidence_id=item.id,accepted=True,verified_by_role="human_owner",note="Verified")
    with pytest.raises(ValueError,match="requires owner approval"):
        engine.advance_stage(stage_id=active.id)
    assert engine.repo.get_stage(active.id).status == "ACTIVE"
    assert RunRepository(connection).get(run.id).status == "RUNNING"


def test_approved_stage_waiting_on_paused_run_requires_explicit_resume(tmp_path):
    connection, project, engineer, customer, run, engine, stages, active = setup(tmp_path, approval=True)
    task = engine.repo.list_tasks(active.id)[0]
    _, evidence = complete_task(engine, task, engineer)
    for item in evidence:
        engine.verify_evidence(evidence_id=item.id,accepted=True,verified_by_role="human_owner",note="Verified")
    StateManager(connection).pause(run.id,reason="Owner paused before stage approval")
    engine.request_stage_approval(stage_id=active.id,requester_id=engineer.id)
    still_waiting = engine.resolve_stage_approval(stage_id=active.id,approved=True,resolved_by_role="human_owner",note="Approved")
    assert still_waiting.status == "AWAITING_APPROVAL"
    assert RunRepository(connection).get(run.id).status == "PAUSED"
    with pytest.raises(ValueError,match="still gated or paused"):
        engine.finalize_approved_stage(stage_id=active.id)
    StateManager(connection).resume(run.id,reason="Owner explicitly resumes")
    assert engine.finalize_approved_stage(stage_id=active.id).status == "COMPLETED"


def test_workflow_configuration_and_audit_event_are_transactional(tmp_path):
    path=tmp_path/"atomic-config.sqlite3"; connection=open_database(path); apply_migrations(connection)
    project=ProjectRepository(connection).create("Atomic workflow config")
    run=RunRepository(connection).create(project.id); StateManager(connection).transition(run.id,"INITIALIZING",reason="Init")
    connection.execute("CREATE TRIGGER reject_workflow_config BEFORE INSERT ON events WHEN NEW.event_type='WORKFLOW_CONFIGURED' BEGIN SELECT RAISE(ABORT,'audit unavailable'); END")
    connection.commit()
    with pytest.raises(sqlite3.IntegrityError,match="audit unavailable"):
        WorkflowEngine(connection).configure(project_id=project.id,run_id=run.id,stages=definition())
    assert connection.execute("SELECT COUNT(*) FROM workflow_stages WHERE run_id=?",(run.id,)).fetchone()[0]==0
    assert connection.execute("SELECT COUNT(*) FROM workflow_tasks WHERE run_id=?",(run.id,)).fetchone()[0]==0
