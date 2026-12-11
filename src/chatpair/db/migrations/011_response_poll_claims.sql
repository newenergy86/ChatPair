ALTER TABLE response_waits ADD COLUMN poll_claim_token TEXT;
ALTER TABLE response_waits ADD COLUMN poll_claimed_at TEXT;
CREATE INDEX idx_response_waits_claim ON response_waits(state, poll_claim_token, next_poll_at);
