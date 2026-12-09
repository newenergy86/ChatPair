CREATE UNIQUE INDEX IF NOT EXISTS idx_participants_id_project ON participants(id,project_id);
CREATE TABLE messages (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL, run_id TEXT NOT NULL,
 conversation_id TEXT NOT NULL, sender_id TEXT NOT NULL, recipient_id TEXT NOT NULL,
 message_type TEXT NOT NULL CHECK (message_type IN ('TASK','QUESTION','ANSWER','DECISION_REQUEST','DECISION','RESULT','APPROVAL_REQUEST','HUMAN_REQUIRED','COMPLETE','ERROR')),
 content TEXT NOT NULL, correlation_id TEXT NOT NULL, idempotency_key TEXT NOT NULL,
 metadata_json TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL,
 FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE RESTRICT,
 FOREIGN KEY(run_id,project_id) REFERENCES runs(id,project_id) ON DELETE RESTRICT,
 FOREIGN KEY(sender_id,project_id) REFERENCES participants(id,project_id) ON DELETE RESTRICT,
 FOREIGN KEY(recipient_id,project_id) REFERENCES participants(id,project_id) ON DELETE RESTRICT,
 UNIQUE(project_id,run_id,idempotency_key)
);
CREATE INDEX idx_messages_project_run_created ON messages(project_id,run_id,created_at,id);
CREATE INDEX idx_messages_correlation ON messages(project_id,run_id,correlation_id);
CREATE TABLE message_queue (
 queue_id INTEGER PRIMARY KEY AUTOINCREMENT,
 message_id TEXT NOT NULL UNIQUE,
 state TEXT NOT NULL CHECK(state IN ('QUEUED','SENDING','DELIVERED','FAILED','DELIVERY_UNKNOWN','CANCELLED')),
 enqueued_at TEXT NOT NULL, updated_at TEXT NOT NULL, error TEXT,
 FOREIGN KEY(message_id) REFERENCES messages(id) ON DELETE RESTRICT
);
CREATE INDEX idx_message_queue_fifo ON message_queue(state,queue_id);

