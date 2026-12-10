-- Persist adapter-specific, non-secret configuration without changing existing adapter types.
ALTER TABLE participants
ADD COLUMN adapter_config_json TEXT NOT NULL DEFAULT '{}'
CHECK (json_valid(adapter_config_json) AND json_type(adapter_config_json) = 'object');
