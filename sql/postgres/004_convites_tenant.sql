CREATE TABLE IF NOT EXISTS tenant_invites (
    id BIGSERIAL PRIMARY KEY,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    invited_by_user_id UUID NOT NULL REFERENCES users_tenant(id) ON DELETE RESTRICT,
    corporate_email VARCHAR(320) NOT NULL,
    full_name TEXT NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'USER',
    token_hash VARCHAR(128) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDENTE',
    expires_at TIMESTAMP NOT NULL,
    accepted_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE (tenant_id, corporate_email, status)
);

CREATE INDEX IF NOT EXISTS idx_tenant_invites_status_exp
    ON tenant_invites (status, expires_at);
