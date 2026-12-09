CREATE TABLE participants (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    participant_key TEXT NOT NULL,
    display_name TEXT NOT NULL CHECK (length(trim(display_name)) > 0),
    role_key TEXT NOT NULL CHECK (length(trim(role_key)) > 0),
    instructions TEXT NOT NULL DEFAULT '',
    adapter_type TEXT NOT NULL DEFAULT 'mock' CHECK (adapter_type = 'mock'),
    enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (project_id, participant_key)
);

CREATE INDEX idx_participants_project ON participants(project_id);
CREATE INDEX idx_participants_role ON participants(project_id, role_key);

CREATE TABLE runs (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'CREATED'
        CHECK (status IN (
            'CREATED', 'INITIALIZING', 'RUNNING', 'PAUSED',
            'HUMAN_REQUIRED', 'COMPLETED', 'FAILED', 'STOPPED'
        )),
    max_handoffs INTEGER NOT NULL DEFAULT 20 CHECK (max_handoffs > 0),
    response_timeout_seconds INTEGER NOT NULL DEFAULT 300
        CHECK (response_timeout_seconds > 0),
    max_duration_seconds INTEGER NOT NULL DEFAULT 3600
        CHECK (max_duration_seconds > 0),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    started_at TEXT,
    finished_at TEXT,
    UNIQUE (id, project_id)
);

CREATE INDEX idx_runs_project_created ON runs(project_id, created_at);
CREATE INDEX idx_runs_status ON runs(status);

CREATE TABLE events (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    run_id TEXT,
    event_type TEXT NOT NULL CHECK (length(trim(event_type)) > 0),
    actor_type TEXT NOT NULL DEFAULT 'system',
    actor_id TEXT,
    target_type TEXT,
    target_id TEXT,
    outcome TEXT,
    reason TEXT,
    correlation_id TEXT,
    payload_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (run_id, project_id) REFERENCES runs(id, project_id) ON DELETE RESTRICT,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT
);

CREATE INDEX idx_events_project_created ON events(project_id, created_at, id);
CREATE INDEX idx_events_run_created ON events(run_id, created_at, id);
CREATE INDEX idx_events_correlation ON events(correlation_id);

CREATE TRIGGER events_prevent_update
BEFORE UPDATE ON events
BEGIN
    SELECT RAISE(ABORT, 'events are append-only');
END;

CREATE TRIGGER events_prevent_delete
BEFORE DELETE ON events
BEGIN
    SELECT RAISE(ABORT, 'events are append-only');
END;
