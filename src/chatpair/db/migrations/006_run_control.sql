ALTER TABLE runs ADD COLUMN handoff_count INTEGER NOT NULL DEFAULT 0 CHECK (handoff_count >= 0);
ALTER TABLE runs ADD COLUMN response_started_at TEXT;
ALTER TABLE runs ADD COLUMN last_handoff_at TEXT;
CREATE INDEX idx_runs_active ON runs(status, updated_at);

CREATE TABLE run_handoffs (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    message_id TEXT NOT NULL,
    sender_id TEXT NOT NULL,
    recipient_id TEXT NOT NULL,
    correlation_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (run_id, project_id) REFERENCES runs(id, project_id) ON DELETE RESTRICT,
    FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE RESTRICT,
    FOREIGN KEY (sender_id, project_id) REFERENCES participants(id, project_id) ON DELETE RESTRICT,
    FOREIGN KEY (recipient_id, project_id) REFERENCES participants(id, project_id) ON DELETE RESTRICT,
    UNIQUE (run_id, message_id),
    UNIQUE (run_id, correlation_id, sender_id, recipient_id)
);
CREATE INDEX idx_run_handoffs_correlation ON run_handoffs(run_id, correlation_id, created_at);
