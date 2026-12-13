from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.repositories.participants import ParticipantRepository
from chatpair.repositories.projects import ProjectRepository
from chatpair.repositories.runs import RunRepository
from chatpair.router import MessageRouter
from chatpair.services.state import StateManager
from chatpair.services.workflow import WorkflowEngine
from chatpair.services.workflow_dispatch import enqueue_ready_workflow_tasks


def test_scheduler_enqueues_assigned_ready_workflow_task_once(tmp_path):
    path = tmp_path / "workflow-dispatch.sqlite3"
    db = open_database(path)
    apply_migrations(db)
    project = ProjectRepository(db).create("Dispatch")
    engineer = ParticipantRepository(db).create(project.id, "eng", "Engineer A", "engineer")
    run = RunRepository(db).create(project.id)
    states = StateManager(db)
    states.transition(run.id, "INITIALIZING", reason="initialize")
    engine = WorkflowEngine(db)
    stages = engine.configure(project_id=project.id, run_id=run.id, stages=[{
        "key":"build", "name":"Build", "objective":"Implement the feature",
        "tasks":[{
            "key":"implementation", "title":"Implement feature", "description":"Build and test it",
            "assigned_participant_id":engineer.id,
            "acceptance_criteria":[{"key":"tests","description":"Automated tests pass"}],
        }],
    }])
    states.transition(run.id, "RUNNING", reason="run")
    engine.start(run_id=run.id)
    task = engine.repo.list_tasks(stages[0].id)[0]
    db.close()

    router = MessageRouter(path)
    assert enqueue_ready_workflow_tasks(path, project.id, router) == 1
    assert enqueue_ready_workflow_tasks(path, project.id, router) == 1

    messages = router.list_for_run(project.id, run.id)
    assert len(messages) == 1
    envelope = messages[0].envelope
    assert envelope.sender_type == "system"
    assert envelope.sender_id is None
    assert envelope.recipient_id == engineer.id
    assert envelope.message_type.value == "TASK"
    assert envelope.metadata["workflow_task_id"] == task.id
    assert "Automated tests pass" in envelope.content
    assert "does not satisfy acceptance criteria" in envelope.content


def test_scheduler_does_not_dispatch_unassigned_or_input_blocked_tasks(tmp_path):
    path = tmp_path / "workflow-dispatch-blocked.sqlite3"
    db = open_database(path)
    apply_migrations(db)
    project = ProjectRepository(db).create("Dispatch blocked")
    engineer = ParticipantRepository(db).create(project.id, "eng", "Engineer A", "engineer")
    run = RunRepository(db).create(project.id)
    states = StateManager(db)
    states.transition(run.id, "INITIALIZING", reason="initialize")
    engine = WorkflowEngine(db)
    stages = engine.configure(project_id=project.id, run_id=run.id, stages=[{
        "key":"build", "name":"Build", "objective":"Implement the feature",
        "required_inputs":["approved_brief"],
        "tasks":[
            {"key":"assigned","title":"Assigned task","assigned_participant_id":engineer.id,
             "acceptance_criteria":[{"key":"tests","description":"Tests pass"}]},
            {"key":"unassigned","title":"Unassigned task",
             "acceptance_criteria":[{"key":"notes","description":"Notes exist"}]},
        ],
    }])
    states.transition(run.id, "RUNNING", reason="run")
    engine.start(run_id=run.id)
    db.close()

    router = MessageRouter(path)
    assert enqueue_ready_workflow_tasks(path, project.id, router) == 0
    assert router.list_for_run(project.id, run.id) == []
