CREATE TABLE workflow_stages (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL, run_id TEXT NOT NULL,
 stage_key TEXT NOT NULL CHECK(length(trim(stage_key))>0), name TEXT NOT NULL CHECK(length(trim(name))>0),
 objective TEXT NOT NULL CHECK(length(trim(objective))>0), sequence INTEGER NOT NULL CHECK(sequence>0),
 required_inputs_json TEXT NOT NULL DEFAULT '[]', allowed_next_stage_keys_json TEXT NOT NULL DEFAULT '[]',
 requires_human_approval INTEGER NOT NULL DEFAULT 0 CHECK(requires_human_approval IN (0,1)),
 approval_request_id TEXT, approval_attempts INTEGER NOT NULL DEFAULT 0 CHECK(approval_attempts>=0), status TEXT NOT NULL DEFAULT 'PENDING'
 CHECK(status IN ('PENDING','READY','ACTIVE','AWAITING_APPROVAL','COMPLETED','BLOCKED')),
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 FOREIGN KEY(run_id,project_id) REFERENCES runs(id,project_id) ON DELETE RESTRICT,
 FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE RESTRICT,
 FOREIGN KEY(approval_request_id) REFERENCES human_decision_requests(id) ON DELETE RESTRICT,
 UNIQUE(run_id,stage_key), UNIQUE(run_id,sequence), UNIQUE(id,project_id,run_id)
);
CREATE INDEX idx_workflow_stages_run_order ON workflow_stages(run_id,sequence);
CREATE INDEX idx_workflow_stages_status ON workflow_stages(run_id,status);
CREATE TABLE workflow_tasks (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL, run_id TEXT NOT NULL, stage_id TEXT NOT NULL,
 task_key TEXT NOT NULL CHECK(length(trim(task_key))>0), title TEXT NOT NULL CHECK(length(trim(title))>0),
 description TEXT NOT NULL DEFAULT '', assigned_participant_id TEXT,
 status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING','READY','IN_PROGRESS','REWORK','COMPLETED','BLOCKED')),
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL, completed_at TEXT,
 FOREIGN KEY(stage_id,project_id,run_id) REFERENCES workflow_stages(id,project_id,run_id) ON DELETE RESTRICT,
 FOREIGN KEY(assigned_participant_id,project_id) REFERENCES participants(id,project_id) ON DELETE RESTRICT,
 UNIQUE(stage_id,task_key), UNIQUE(id,project_id,run_id)
);
CREATE INDEX idx_workflow_tasks_stage ON workflow_tasks(stage_id,status);
CREATE INDEX idx_workflow_tasks_assignee ON workflow_tasks(assigned_participant_id,status);
CREATE TABLE task_acceptance_criteria (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL, run_id TEXT NOT NULL, task_id TEXT NOT NULL,
 criterion_key TEXT NOT NULL CHECK(length(trim(criterion_key))>0), description TEXT NOT NULL CHECK(length(trim(description))>0),
 is_required INTEGER NOT NULL DEFAULT 1 CHECK(is_required IN (0,1)), sequence INTEGER NOT NULL CHECK(sequence>0), created_at TEXT NOT NULL,
 FOREIGN KEY(task_id,project_id,run_id) REFERENCES workflow_tasks(id,project_id,run_id) ON DELETE RESTRICT,
 UNIQUE(task_id,criterion_key), UNIQUE(task_id,sequence), UNIQUE(id,task_id,project_id,run_id)
);
CREATE INDEX idx_task_criteria_task ON task_acceptance_criteria(task_id,sequence);
CREATE TABLE task_evidence (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL, run_id TEXT NOT NULL, task_id TEXT NOT NULL, criterion_id TEXT NOT NULL,
 submitted_by TEXT NOT NULL, evidence_type TEXT NOT NULL CHECK(evidence_type IN ('text','test_result','commit','file_reference','url')),
 content TEXT NOT NULL CHECK(length(trim(content))>0), status TEXT NOT NULL DEFAULT 'SUBMITTED' CHECK(status IN ('SUBMITTED','VERIFIED','REJECTED','SUPERSEDED')),
 verification_note TEXT, verified_by TEXT, created_at TEXT NOT NULL, verified_at TEXT,
 FOREIGN KEY(criterion_id,task_id,project_id,run_id) REFERENCES task_acceptance_criteria(id,task_id,project_id,run_id) ON DELETE RESTRICT,
 FOREIGN KEY(task_id,project_id,run_id) REFERENCES workflow_tasks(id,project_id,run_id) ON DELETE RESTRICT,
 FOREIGN KEY(submitted_by,project_id) REFERENCES participants(id,project_id) ON DELETE RESTRICT,
 CHECK((status='SUBMITTED' AND verified_at IS NULL AND verified_by IS NULL) OR
       (status IN ('VERIFIED','REJECTED','SUPERSEDED') AND verified_at IS NOT NULL AND verified_by IS NOT NULL))
);
CREATE INDEX idx_task_evidence_criterion ON task_evidence(criterion_id,status,created_at);
CREATE INDEX idx_task_evidence_task ON task_evidence(task_id,created_at);

CREATE TABLE workflow_stage_inputs (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL, run_id TEXT NOT NULL, stage_id TEXT NOT NULL,
 input_key TEXT NOT NULL CHECK(length(trim(input_key))>0), content TEXT NOT NULL CHECK(length(trim(content))>0),
 supplied_by TEXT NOT NULL, created_at TEXT NOT NULL,
 FOREIGN KEY(stage_id,project_id,run_id) REFERENCES workflow_stages(id,project_id,run_id) ON DELETE RESTRICT,
 FOREIGN KEY(supplied_by,project_id) REFERENCES participants(id,project_id) ON DELETE RESTRICT,
 UNIQUE(stage_id,input_key)
);
CREATE INDEX idx_workflow_stage_inputs ON workflow_stage_inputs(stage_id,input_key);
