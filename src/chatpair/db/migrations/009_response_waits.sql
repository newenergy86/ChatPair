CREATE TABLE response_waits (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    message_id TEXT NOT NULL UNIQUE,
    idempotency_key TEXT NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('WAITING','COMPLETE','FAILED','UNKNOWN','TIMED_OUT','CANCELLED')),
    poll_interval_seconds REAL NOT NULL CHECK(poll_interval_seconds > 0),
    poll_count INTEGER NOT NULL DEFAULT 0 CHECK(poll_count >= 0),
    started_at TEXT NOT NULL,
    next_poll_at TEXT NOT NULL,
    deadline_at TEXT NOT NULL,
    completed_at TEXT,
    error TEXT,
    reply_type TEXT,
    reply_content TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(run_id,project_id) REFERENCES runs(id,project_id) ON DELETE RESTRICT,
    FOREIGN KEY(message_id) REFERENCES messages(id) ON DELETE RESTRICT,
    CHECK((reply_type IS NULL AND reply_content IS NULL) OR
          (reply_type IS NOT NULL AND reply_content IS NOT NULL))
);
CREATE INDEX idx_response_waits_due ON response_waits(state,next_poll_at);
CREATE INDEX idx_response_waits_run ON response_waits(run_id,state);
