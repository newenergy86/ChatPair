"""Bridge active workflow tasks to the system-originated message queue."""

import json
from contextlib import closing
from pathlib import Path

from chatpair.db.connection import open_database
from chatpair.models.message import MessageType


def enqueue_ready_workflow_tasks(database_path: Path, project_id: str, router, *, limit: int = 100) -> int:
    """Queue one idempotent system instruction for each eligible assigned task.

    This schedules work; it does not mark a task started/completed or accept evidence.
    """
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    with closing(open_database(database_path)) as connection:
        rows = connection.execute(
            """SELECT t.*, s.stage_key, s.name AS stage_name, s.objective,
                      s.required_inputs_json, p.display_name AS assignee_name
               FROM workflow_tasks t
               JOIN workflow_stages s ON s.id=t.stage_id
               JOIN runs r ON r.id=t.run_id
               JOIN participants p ON p.id=t.assigned_participant_id AND p.project_id=t.project_id
               WHERE t.project_id=? AND t.status IN ('READY','REWORK')
                 AND s.status='ACTIVE' AND r.status='RUNNING' AND p.enabled=1
               ORDER BY t.created_at,t.id LIMIT ?""",
            (project_id, limit),
        ).fetchall()
        queued = 0
        for row in rows:
            task = dict(row)
            required = json.loads(task["required_inputs_json"])
            if required:
                supplied = {item["input_key"] for item in connection.execute(
                    "SELECT input_key FROM workflow_stage_inputs WHERE stage_id=?", (task["stage_id"],)
                ).fetchall()}
                if any(key not in supplied for key in required):
                    continue
            criteria = connection.execute(
                """SELECT criterion_key,description,is_required FROM task_acceptance_criteria
                   WHERE task_id=? ORDER BY sequence""", (task["id"],)
            ).fetchall()
            criteria_text = "\\n".join(
                f"- {item['criterion_key']}: {item['description']}" + (" (required)" if item["is_required"] else " (optional)")
                for item in criteria
            ) or "No acceptance criteria were defined."
            content = (
                f"Workflow task assignment\\nStage: {task['stage_name']} ({task['stage_key']})\\n"
                f"Stage objective: {task['objective']}\\nTask: {task['title']} ({task['task_key']})\\n"
                f"Description: {task['description'] or 'No additional description.'}\\n"
                f"Acceptance criteria:\\n{criteria_text}\\n\\n"
                "Please perform the assigned work and reply with a concise status and references to evidence. "
                "A reply alone does not satisfy acceptance criteria; submit verifiable evidence through the workflow."
            )
            # updated_at changes on a genuine rework/reassignment cycle; stable between scheduler ticks.
            idempotency_key = f"workflow-task:{task['id']}:{task['updated_at']}"
            router.enqueue_system(
                project_id=project_id, run_id=task["run_id"], conversation_id=task["run_id"],
                recipient_id=task["assigned_participant_id"], message_type=MessageType.TASK,
                content=content, correlation_id=task["id"], idempotency_key=idempotency_key,
                metadata={"workflow_task_id":task["id"],"workflow_stage_id":task["stage_id"],
                          "workflow_task_key":task["task_key"],"workflow_stage_key":task["stage_key"]},
            )
            queued += 1
        return queued
