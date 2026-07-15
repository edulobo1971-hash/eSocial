CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cnpj VARCHAR(14) NOT NULL UNIQUE,
    company_name TEXT NOT NULL,
    responsible_name TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS users_tenant (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL,
    cpf VARCHAR(11) NOT NULL,
    corporate_email VARCHAR(320) NOT NULL,
    role VARCHAR(30) NOT NULL,
    status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE (tenant_id, corporate_email)
);

CREATE TABLE IF NOT EXISTS first_access_requests (
    id BIGSERIAL PRIMARY KEY,
    cnpj VARCHAR(14) NOT NULL,
    company_name TEXT NOT NULL,
    responsible_name TEXT NOT NULL,
    cpf VARCHAR(11) NOT NULL,
    corporate_email VARCHAR(320) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDENTE',
    tenant_id UUID,
    user_id UUID,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    approved_at TIMESTAMP,
    UNIQUE (cnpj, corporate_email, status)
);

CREATE INDEX IF NOT EXISTS idx_first_access_requests_status
    ON first_access_requests (status, created_at);
