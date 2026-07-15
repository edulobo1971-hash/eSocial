CREATE TABLE IF NOT EXISTS email_outbox (
    id BIGSERIAL PRIMARY KEY,
    tenant_id UUID NOT NULL,
    event_type VARCHAR(50) NOT NULL,
    to_email VARCHAR(320) NOT NULL,
    from_email VARCHAR(320) NOT NULL,
    subject TEXT NOT NULL,
    template_name VARCHAR(100) NOT NULL,
    payload_json JSONB NOT NULL,
    correlation_id VARCHAR(100) NOT NULL UNIQUE,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    attempts INTEGER NOT NULL DEFAULT 0,
    next_attempt_at TIMESTAMP NOT NULL DEFAULT NOW(),
    provider_message_id VARCHAR(255),
    last_error TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    sent_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_email_outbox_status_next_attempt
    ON email_outbox (status, next_attempt_at);

CREATE TABLE IF NOT EXISTS email_dead_letter (
    id BIGSERIAL PRIMARY KEY,
    outbox_id BIGINT NOT NULL,
    tenant_id UUID NOT NULL,
    to_email VARCHAR(320) NOT NULL,
    subject TEXT NOT NULL,
    payload_json JSONB NOT NULL,
    failure_reason TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_email_dead_letter_outbox
        FOREIGN KEY (outbox_id)
        REFERENCES email_outbox(id)
        ON DELETE CASCADE
);
