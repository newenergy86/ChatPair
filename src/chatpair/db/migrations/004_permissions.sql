CREATE TABLE permission_grants (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    participant_id TEXT NOT NULL,
    action_key TEXT NOT NULL CHECK (length(trim(action_key)) > 0),
    scope_key TEXT NOT NULL CHECK (length(trim(scope_key)) > 0),
    granted_by TEXT NOT NULL CHECK (length(trim(granted_by)) > 0),
    created_at TEXT NOT NULL,
    revoked_at TEXT,
    FOREIGN KEY (participant_id, project_id)
        REFERENCES participants(id, project_id) ON DELETE RESTRICT,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT,
    UNIQUE (participant_id, action_key, scope_key, created_at)
);
CREATE INDEX idx_permission_grants_active
    ON permission_grants(project_id, participant_id, action_key, scope_key, revoked_at);
