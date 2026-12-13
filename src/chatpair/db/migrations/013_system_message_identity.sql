-- Add a first-class orchestration system actor without impersonating a human or participant.
CREATE TABLE messages_new (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL, run_id TEXT NOT NULL,
 conversation_id TEXT NOT NULL, sender_type TEXT NOT NULL DEFAULT 'participant'
   CHECK (sender_type IN ('participant','human_owner','system')),
 sender_id TEXT, recipient_id TEXT NOT NULL,
 message_type TEXT NOT NULL CHECK (message_type IN ('TASK','QUESTION','ANSWER','DECISION_REQUEST','DECISION','RESULT','APPROVAL_REQUEST','HUMAN_REQUIRED','COMPLETE','ERROR')),
 content TEXT NOT NULL, correlation_id TEXT NOT NULL, idempotency_key TEXT NOT NULL,
 metadata_json TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL,
 FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE RESTRICT,
 FOREIGN KEY(run_id,project_id) REFERENCES runs(id,project_id) ON DELETE RESTRICT,
 FOREIGN KEY(sender_id,project_id) REFERENCES participants(id,project_id) ON DELETE RESTRICT,
 FOREIGN KEY(recipient_id,project_id) REFERENCES participants(id,project_id) ON DELETE RESTRICT,
 CHECK ((sender_type='participant' AND sender_id IS NOT NULL) OR
        (sender_type IN ('human_owner','system') AND sender_id IS NULL)),
 UNIQUE(project_id,run_id,idempotency_key)
);
INSERT INTO messages_new
 (id,project_id,run_id,conversation_id,sender_type,sender_id,recipient_id,message_type,content,
  correlation_id,idempotency_key,metadata_json,created_at)
SELECT id,project_id,run_id,conversation_id,sender_type,sender_id,recipient_id,message_type,content,
       correlation_id,idempotency_key,metadata_json,created_at FROM messages;
DROP TABLE messages;
ALTER TABLE messages_new RENAME TO messages;
CREATE INDEX idx_messages_project_run_created ON messages(project_id,run_id,created_at,id);
CREATE INDEX idx_messages_correlation ON messages(project_id,run_id,correlation_id);

CREATE TABLE run_handoffs_new (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL, run_id TEXT NOT NULL, message_id TEXT NOT NULL,
 sender_type TEXT NOT NULL DEFAULT 'participant' CHECK (sender_type IN ('participant','human_owner','system')),
 sender_id TEXT, recipient_id TEXT NOT NULL, correlation_id TEXT NOT NULL, created_at TEXT NOT NULL,
 FOREIGN KEY (run_id,project_id) REFERENCES runs(id,project_id) ON DELETE RESTRICT,
 FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE RESTRICT,
 FOREIGN KEY (sender_id,project_id) REFERENCES participants(id,project_id) ON DELETE RESTRICT,
 FOREIGN KEY (recipient_id,project_id) REFERENCES participants(id,project_id) ON DELETE RESTRICT,
 CHECK ((sender_type='participant' AND sender_id IS NOT NULL) OR
        (sender_type IN ('human_owner','system') AND sender_id IS NULL)),
 UNIQUE (run_id,message_id),
 UNIQUE (run_id,correlation_id,sender_type,sender_id,recipient_id)
);
INSERT INTO run_handoffs_new
 (id,project_id,run_id,message_id,sender_type,sender_id,recipient_id,correlation_id,created_at)
SELECT id,project_id,run_id,message_id,sender_type,sender_id,recipient_id,correlation_id,created_at FROM run_handoffs;
DROP TABLE run_handoffs;
ALTER TABLE run_handoffs_new RENAME TO run_handoffs;
CREATE INDEX idx_run_handoffs_correlation ON run_handoffs(run_id,correlation_id,created_at);

CREATE TRIGGER messages_no_update
BEFORE UPDATE ON messages BEGIN SELECT RAISE(ABORT, 'message envelopes are immutable'); END;
CREATE TRIGGER messages_no_delete
BEFORE DELETE ON messages BEGIN SELECT RAISE(ABORT, 'message envelopes are retained'); END;
