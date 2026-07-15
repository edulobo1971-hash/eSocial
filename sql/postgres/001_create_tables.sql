CREATE TABLE IF NOT EXISTS esocial_rubricas (
    id BIGSERIAL PRIMARY KEY,
    codigo VARCHAR(50) NOT NULL UNIQUE,
    descricao TEXT NOT NULL,
    natureza VARCHAR(20),
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS esocial_totalizadores (
    id BIGSERIAL PRIMARY KEY,
    periodo VARCHAR(7) NOT NULL UNIQUE,
    total_bruto NUMERIC(18,2),
    total_liquido NUMERIC(18,2),
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS esocial_gestao_folha (
    id BIGSERIAL PRIMARY KEY,
    competencia VARCHAR(7) NOT NULL UNIQUE,
    qtd_colaboradores INTEGER,
    status VARCHAR(30),
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);
