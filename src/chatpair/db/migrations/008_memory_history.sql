CREATE TABLE project_memory_entries (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    memory_key TEXT NOT NULL CHECK(length(trim(memory_key))>0),
    category TEXT NOT NULL CHECK(length(trim(category))>0),
    content_json TEXT NOT NULL CHECK(json_valid(content_json)),
    status TEXT NOT NULL DEFAULT 'PROPOSED'
        CHECK(status IN ('PROPOSED','APPROVED','SUPERSEDED','REJECTED')),
    source_type TEXT NOT NULL CHECK(source_type IN ('message','event','decision','manual')),
    source_id TEXT,
    created_by_type TEXT NOT NULL CHECK(length(trim(created_by_type))>0),
    created_by_id TEXT,
    approved_by TEXT,
    approved_at TEXT,
    supersedes_entry_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(id,project_id),
    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE RESTRICT,
    FOREIGN KEY(supersedes_entry_id) REFERENCES project_memory_entries(id) ON DELETE RESTRICT,
    CHECK((source_type='manual' AND source_id IS NULL) OR
          (source_type!='manual' AND source_id IS NOT NULL AND length(trim(source_id))>0)),
    CHECK((status IN ('APPROVED','SUPERSEDED') AND approved_by IS NOT NULL AND approved_at IS NOT NULL) OR
          (status IN ('PROPOSED','REJECTED') AND approved_by IS NULL AND approved_at IS NULL)),
    CHECK(supersedes_entry_id IS NULL OR supersedes_entry_id!=id)
);
CREATE INDEX idx_project_memory_status ON project_memory_entries(project_id,status,category,memory_key,created_at);
CREATE INDEX idx_project_memory_source ON project_memory_entries(project_id,source_type,source_id);
CREATE UNIQUE INDEX idx_project_memory_one_approved_key
    ON project_memory_entries(project_id,category,memory_key) WHERE status='APPROVED';
CREATE INDEX idx_project_memory_supersedes ON project_memory_entries(supersedes_entry_id);

CREATE TRIGGER project_memory_no_delete
BEFORE DELETE ON project_memory_entries
BEGIN
    SELECT RAISE(ABORT, 'project memory entries are retained; use status transitions');
END;

CREATE TABLE project_memory_links (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    entry_id TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK(source_type IN ('message','event','decision','manual')),
    source_id TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE RESTRICT,
    FOREIGN KEY(entry_id,project_id) REFERENCES project_memory_entries(id,project_id) ON DELETE RESTRICT,
    CHECK((source_type='manual' AND source_id IS NULL) OR
          (source_type!='manual' AND source_id IS NOT NULL AND length(trim(source_id))>0))
);
CREATE INDEX idx_project_memory_links_entry ON project_memory_links(entry_id,created_at);
CREATE INDEX idx_project_memory_links_source ON project_memory_links(project_id,source_type,source_id);

CREATE TRIGGER project_memory_immutable_fields
BEFORE UPDATE OF id,project_id,memory_key,category,content_json,source_type,source_id,
                 created_by_type,created_by_id,supersedes_entry_id,created_at
ON project_memory_entries
BEGIN
    SELECT RAISE(ABORT, 'project memory content and provenance are immutable');
END;
CREATE TRIGGER project_memory_valid_status_transition
BEFORE UPDATE OF status ON project_memory_entries
WHEN NOT ((OLD.status='PROPOSED' AND NEW.status IN ('APPROVED','REJECTED')) OR
          (OLD.status='APPROVED' AND NEW.status='SUPERSEDED'))
BEGIN
    SELECT RAISE(ABORT, 'invalid project memory status transition');
END;
CREATE TRIGGER project_memory_links_no_update
BEFORE UPDATE ON project_memory_links
BEGIN
    SELECT RAISE(ABORT, 'project memory links are append-only');
END;
CREATE TRIGGER project_memory_links_no_delete
BEFORE DELETE ON project_memory_links
BEGIN
    SELECT RAISE(ABORT, 'project memory links are append-only');
END;

CREATE TRIGGER messages_no_update
BEFORE UPDATE ON messages
BEGIN
    SELECT RAISE(ABORT, 'message envelopes are immutable');
END;
CREATE TRIGGER messages_no_delete
BEFORE DELETE ON messages
BEGIN
    SELECT RAISE(ABORT, 'message envelopes are retained');
END;
