CREATE TABLE human_decision_requests (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    requester_id TEXT NOT NULL,
    action_key TEXT NOT NULL CHECK (length(trim(action_key)) > 0),
    scope_key TEXT,
    reason TEXT NOT NULL CHECK (length(trim(reason)) > 0),
    context_json TEXT NOT NULL DEFAULT '{}',
    idempotency_key TEXT NOT NULL CHECK (length(trim(idempotency_key)) > 0),
    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED')),
    resume_status TEXT NOT NULL CHECK (resume_status IN ('RUNNING', 'PAUSED')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    resolved_at TEXT,
    resolved_by TEXT,
    resolution_note TEXT,
    consumed_at TEXT,
    FOREIGN KEY (run_id, project_id) REFERENCES runs(id, project_id) ON DELETE RESTRICT,
    FOREIGN KEY (requester_id, project_id) REFERENCES participants(id, project_id) ON DELETE RESTRICT,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT,
    UNIQUE (project_id, run_id, idempotency_key),
    CHECK (
        (status = 'PENDING' AND resolved_at IS NULL AND resolved_by IS NULL)
        OR (status IN ('APPROVED', 'REJECTED') AND resolved_at IS NOT NULL AND resolved_by IS NOT NULL)
    ),
    CHECK (consumed_at IS NULL OR status = 'APPROVED')
);
CREATE INDEX idx_human_decisions_pending
    ON human_decision_requests(project_id, status, created_at, id);
CREATE INDEX idx_human_decisions_run
    ON human_decision_requests(project_id, run_id, status, created_at);
