import json
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.engine import Engine


class Module2ExecutionRepository:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self._ensure_table()
        self._ensure_staging_table()
        self._ensure_rubricas_table_shape()

    def _ensure_table(self) -> None:
        create_table_query = text(
            """
            CREATE TABLE IF NOT EXISTS module2_executions (
                id BIGSERIAL PRIMARY KEY,
                tenant_id UUID NOT NULL,
                user_id UUID NOT NULL,
                extraction_type TEXT NOT NULL,
                reference_period TEXT NOT NULL DEFAULT '',
                scope TEXT NOT NULL,
                status TEXT NOT NULL,
                message TEXT NOT NULL,
                items_json TEXT NOT NULL,
                next_steps_json TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT NOW()
            )
            """
        )
        create_index_query = text(
            """
            CREATE INDEX IF NOT EXISTS idx_module2_executions_tenant_created
            ON module2_executions (tenant_id, created_at DESC)
            """
        )
        with self.engine.begin() as conn:
            conn.execute(create_table_query)
            conn.execute(create_index_query)

    def _ensure_staging_table(self) -> None:
        create_table_query = text(
            """
            CREATE TABLE IF NOT EXISTS module2_staging_payloads (
                id BIGSERIAL PRIMARY KEY,
                tenant_id UUID NOT NULL,
                user_id UUID NOT NULL,
                extraction_type TEXT NOT NULL,
                reference_period TEXT NOT NULL,
                scope TEXT NOT NULL,
                source TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT NOW()
            )
            """
        )
        create_index_query = text(
            """
            CREATE INDEX IF NOT EXISTS idx_module2_staging_tenant_created
            ON module2_staging_payloads (tenant_id, created_at DESC)
            """
        )
        with self.engine.begin() as conn:
            conn.execute(create_table_query)
            conn.execute(create_index_query)

    def _ensure_rubricas_table_shape(self) -> None:
        create_table_query = text(
            """
            CREATE TABLE IF NOT EXISTS esocial_rubricas (
                id BIGSERIAL PRIMARY KEY,
                tenant_id UUID,
                cnpj_fk VARCHAR(14),
                tabela_rubrica VARCHAR(10),
                inicio_validade VARCHAR(7),
                termino_validade VARCHAR(7),
                descricao_rubrica TEXT,
                natureza_rubrica VARCHAR(10),
                tipo_rubrica VARCHAR(30),
                incidencia_cp VARCHAR(10),
                incidencia_ir VARCHAR(10),
                incidencia_fgts VARCHAR(10),
                data_recepcao TIMESTAMP,
                acao VARCHAR(20),
                codigo TEXT,
                descricao TEXT,
                natureza TEXT,
                created_at TIMESTAMP NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMP NOT NULL DEFAULT NOW()
            )
            """
        )
        alter_queries = [
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS tenant_id UUID"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS cnpj_fk VARCHAR(14)"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS tabela_rubrica VARCHAR(10)"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS inicio_validade VARCHAR(7)"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS termino_validade VARCHAR(7)"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS descricao_rubrica TEXT"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS natureza_rubrica VARCHAR(10)"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS tipo_rubrica VARCHAR(30)"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS incidencia_cp VARCHAR(10)"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS incidencia_ir VARCHAR(10)"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS incidencia_fgts VARCHAR(10)"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS data_recepcao TIMESTAMP"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS acao VARCHAR(20)"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS codigo TEXT"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS descricao TEXT"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS natureza TEXT"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS created_at TIMESTAMP NOT NULL DEFAULT NOW()"),
            text("ALTER TABLE esocial_rubricas ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP NOT NULL DEFAULT NOW()"),
            text("UPDATE esocial_rubricas SET tabela_rubrica = COALESCE(NULLIF(tabela_rubrica, ''), '01') WHERE tabela_rubrica IS NULL OR tabela_rubrica = ''"),
            text(
                """
                UPDATE esocial_rubricas
                SET tabela_rubrica = CASE
                    WHEN COALESCE(tabela_rubrica, '') ~ '^[0-9]+$' THEN CAST(CAST(tabela_rubrica AS INTEGER) AS TEXT)
                    ELSE UPPER(tabela_rubrica)
                END
                WHERE COALESCE(tabela_rubrica, '') <> ''
                """
            ),
            text("ALTER TABLE esocial_rubricas DROP CONSTRAINT IF EXISTS esocial_rubricas_codigo_key"),
        ]
        index_queries = [
            text("CREATE INDEX IF NOT EXISTS idx_esocial_rubricas_tenant ON esocial_rubricas (tenant_id)"),
            text("CREATE INDEX IF NOT EXISTS idx_esocial_rubricas_cnpj_fk ON esocial_rubricas (cnpj_fk)"),
            text("CREATE INDEX IF NOT EXISTS idx_esocial_rubricas_tabela_rubrica ON esocial_rubricas (tabela_rubrica)"),
            text("CREATE INDEX IF NOT EXISTS idx_esocial_rubricas_inicio_validade ON esocial_rubricas (inicio_validade)"),
            text("DROP INDEX IF EXISTS uq_esocial_rubricas_tenant_cnpj_codigo_ini"),
            text(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS uq_esocial_rubricas_tenant_cnpj_tabela_codigo_ini_recep
                ON esocial_rubricas (
                    tenant_id,
                    cnpj_fk,
                    tabela_rubrica,
                    codigo,
                    COALESCE(inicio_validade, ''),
                    COALESCE(data_recepcao, TIMESTAMP '1970-01-01 00:00:00')
                )
                """
            ),
        ]

        with self.engine.begin() as conn:
            conn.execute(create_table_query)
            for query in alter_queries:
                conn.execute(query)
            for query in index_queries:
                conn.execute(query)

    def insert_staging_payload(
        self,
        *,
        tenant_id: str,
        user_id: str,
        extraction_type: str,
        reference_period: str,
        scope: str,
        source: str,
        payload: dict,
    ) -> int:
        query = text(
            """
            INSERT INTO module2_staging_payloads (
                tenant_id,
                user_id,
                extraction_type,
                reference_period,
                scope,
                source,
                payload_json
            )
            VALUES (
                CAST(:tenant_id AS UUID),
                CAST(:user_id AS UUID),
                :extraction_type,
                :reference_period,
                :scope,
                :source,
                :payload_json
            )
            RETURNING id
            """
        )
        params = {
            "tenant_id": tenant_id,
            "user_id": user_id,
            "extraction_type": extraction_type,
            "reference_period": reference_period,
            "scope": scope,
            "source": source,
            "payload_json": json.dumps(payload, ensure_ascii=False, default=str),
        }
        with self.engine.begin() as conn:
            staging_id = conn.execute(query, params).scalar_one()
        return int(staging_id)

    def insert_execution(
        self,
        *,
        tenant_id: str,
        user_id: str,
        extraction_type: str,
        reference_period: str,
        scope: str,
        status: str,
        message: str,
        items: list[dict],
        next_steps: list[str],
    ) -> int:
        query = text(
            """
            INSERT INTO module2_executions (
                tenant_id,
                user_id,
                extraction_type,
                reference_period,
                scope,
                status,
                message,
                items_json,
                next_steps_json
            )
            VALUES (
                CAST(:tenant_id AS UUID),
                CAST(:user_id AS UUID),
                :extraction_type,
                :reference_period,
                :scope,
                :status,
                :message,
                :items_json,
                :next_steps_json
            )
            RETURNING id
            """
        )
        params = {
            "tenant_id": tenant_id,
            "user_id": user_id,
            "extraction_type": extraction_type,
            "reference_period": reference_period,
            "scope": scope,
            "status": status,
            "message": message,
            "items_json": json.dumps(items, ensure_ascii=False),
            "next_steps_json": json.dumps(next_steps, ensure_ascii=False),
        }
        with self.engine.begin() as conn:
            execution_id = conn.execute(query, params).scalar_one()
        return int(execution_id)

    def list_recent_executions(self, tenant_id: str, limit: int = 5) -> list[dict]:
        query = text(
            """
            SELECT id,
                   extraction_type,
                   reference_period,
                   scope,
                   status,
                   message,
                   items_json,
                   next_steps_json,
                   created_at
            FROM module2_executions
            WHERE tenant_id = CAST(:tenant_id AS UUID)
            ORDER BY created_at DESC, id DESC
            LIMIT :limit
            """
        )
        with self.engine.begin() as conn:
            rows = conn.execute(query, {"tenant_id": tenant_id, "limit": max(1, min(limit, 20))}).mappings().all()

        executions: list[dict] = []
        for row in rows:
            executions.append(
                {
                    "id": int(row["id"]),
                    "extraction_type": row["extraction_type"],
                    "reference_period": row["reference_period"],
                    "scope": row["scope"],
                    "status": row["status"],
                    "message": row["message"],
                    "items": json.loads(row["items_json"]),
                    "next_steps": json.loads(row["next_steps_json"]),
                    "created_at": row["created_at"].isoformat() if isinstance(row["created_at"], datetime) else str(row["created_at"]),
                }
            )
        return executions

    def _table_exists(self, table_name: str) -> bool:
        query = text("SELECT to_regclass(:table_name)")
        with self.engine.begin() as conn:
            result = conn.execute(query, {"table_name": table_name}).scalar_one_or_none()
        return result is not None

    def fetch_rubricas(
        self,
        *,
        tenant_id: str,
        cnpj_fk: str,
        tabela_rubrica: str,
        reference_period: str,
        limit: int = 200,
        offset: int = 0,
    ) -> list[dict]:
        if not self._table_exists("public.esocial_rubricas"):
            return []

        query = text(
            """
            SELECT tenant_id::text AS tenant_id,
                   cnpj_fk,
                     tabela_rubrica,
                   inicio_validade,
                   termino_validade,
                   COALESCE(descricao_rubrica, descricao, codigo) AS descricao_rubrica,
                   COALESCE(natureza_rubrica, natureza) AS natureza_rubrica,
                   tipo_rubrica,
                   incidencia_cp,
                   incidencia_ir,
                   incidencia_fgts,
                   data_recepcao,
                   COALESCE(acao, 'ATIVA') AS acao,
                   codigo
            FROM esocial_rubricas
            WHERE (:tenant_id = '' OR tenant_id = CAST(:tenant_id AS UUID))
              AND (:cnpj_fk = '' OR cnpj_fk = :cnpj_fk)
                            AND (:tabela_rubrica = '' OR COALESCE(tabela_rubrica, '') = :tabela_rubrica)
              AND (:reference_period = '' OR COALESCE(inicio_validade, '') >= :reference_period)
                        ORDER BY tabela_rubrica ASC NULLS LAST, inicio_validade ASC NULLS LAST, data_recepcao DESC NULLS LAST, codigo ASC NULLS LAST, id DESC
            LIMIT :limit
                        OFFSET :offset
            """
        )
        with self.engine.begin() as conn:
            rows = conn.execute(
                query,
                {
                    "tenant_id": tenant_id,
                    "cnpj_fk": cnpj_fk,
                    "tabela_rubrica": tabela_rubrica,
                    "reference_period": reference_period,
                    "limit": max(1, min(limit, 2000)),
                    "offset": max(0, offset),
                },
            ).mappings().all()

        return [
            {
                "tenant_id": row.get("tenant_id"),
                "cnpj_fk": row.get("cnpj_fk"),
                "tabela_rubrica": row.get("tabela_rubrica"),
                "inicio_validade": row.get("inicio_validade"),
                "termino_validade": row.get("termino_validade"),
                "descricao_rubrica": row.get("descricao_rubrica"),
                "natureza_rubrica": row.get("natureza_rubrica"),
                "tipo_rubrica": row.get("tipo_rubrica"),
                "incidencia_cp": row.get("incidencia_cp"),
                "incidencia_ir": row.get("incidencia_ir"),
                "incidencia_fgts": row.get("incidencia_fgts"),
                "data_recepcao": row.get("data_recepcao"),
                "acao": row.get("acao"),
                "codigo_rubrica": row.get("codigo"),
            }
            for row in rows
        ]

    def count_rubricas(
        self,
        *,
        tenant_id: str,
        cnpj_fk: str,
        tabela_rubrica: str,
        reference_period: str,
    ) -> int:
        if not self._table_exists("public.esocial_rubricas"):
            return 0

        query = text(
            """
            SELECT COUNT(*)
            FROM esocial_rubricas
            WHERE (:tenant_id = '' OR tenant_id = CAST(:tenant_id AS UUID))
              AND (:cnpj_fk = '' OR cnpj_fk = :cnpj_fk)
                            AND (:tabela_rubrica = '' OR COALESCE(tabela_rubrica, '') = :tabela_rubrica)
              AND (:reference_period = '' OR COALESCE(inicio_validade, '') >= :reference_period)
            """
        )
        with self.engine.begin() as conn:
            total = conn.execute(
                query,
                {
                    "tenant_id": tenant_id,
                    "cnpj_fk": cnpj_fk,
                    "tabela_rubrica": tabela_rubrica,
                    "reference_period": reference_period,
                },
            ).scalar_one()
        return int(total or 0)

    def upsert_rubricas_for_tenant(
        self,
        *,
        tenant_id: str,
        cnpj_fk: str,
        tabela_rubrica: str,
        rows: list[dict],
    ) -> dict:
        if not rows:
            return {"inserted": 0, "updated": 0}

        update_query = text(
            """
            UPDATE esocial_rubricas
            SET termino_validade = :termino_validade,
                                tabela_rubrica = :tabela_rubrica,
                descricao_rubrica = :descricao_rubrica,
                natureza_rubrica = :natureza_rubrica,
                tipo_rubrica = :tipo_rubrica,
                incidencia_cp = :incidencia_cp,
                incidencia_ir = :incidencia_ir,
                incidencia_fgts = :incidencia_fgts,
                data_recepcao = :data_recepcao,
                acao = :acao,
                descricao = :descricao,
                natureza = :natureza,
                updated_at = NOW()
            WHERE tenant_id = CAST(:tenant_id AS UUID)
              AND cnpj_fk = :cnpj_fk
                            AND COALESCE(tabela_rubrica, '') = COALESCE(:tabela_rubrica, '')
              AND codigo = :codigo
              AND COALESCE(inicio_validade, '') = COALESCE(:inicio_validade, '')
                            AND COALESCE(data_recepcao, TIMESTAMP '1970-01-01 00:00:00') = COALESCE(:data_recepcao, TIMESTAMP '1970-01-01 00:00:00')
            """
        )

        legacy_update_query = text(
            """
            UPDATE esocial_rubricas
            SET tenant_id = CAST(:tenant_id AS UUID),
                cnpj_fk = :cnpj_fk,
                                tabela_rubrica = :tabela_rubrica,
                inicio_validade = :inicio_validade,
                termino_validade = :termino_validade,
                descricao_rubrica = :descricao_rubrica,
                natureza_rubrica = :natureza_rubrica,
                tipo_rubrica = :tipo_rubrica,
                incidencia_cp = :incidencia_cp,
                incidencia_ir = :incidencia_ir,
                incidencia_fgts = :incidencia_fgts,
                data_recepcao = :data_recepcao,
                acao = :acao,
                descricao = :descricao,
                natureza = :natureza,
                updated_at = NOW()
                        WHERE tenant_id = CAST(:tenant_id AS UUID)
                            AND cnpj_fk = :cnpj_fk
                            AND COALESCE(tabela_rubrica, '') = ''
                            AND codigo = :codigo
                            AND COALESCE(inicio_validade, '') = COALESCE(:inicio_validade, '')
            """
        )

        insert_query = text(
            """
            INSERT INTO esocial_rubricas (
                tenant_id,
                cnpj_fk,
                tabela_rubrica,
                inicio_validade,
                termino_validade,
                descricao_rubrica,
                natureza_rubrica,
                tipo_rubrica,
                incidencia_cp,
                incidencia_ir,
                incidencia_fgts,
                data_recepcao,
                acao,
                codigo,
                descricao,
                natureza
            )
            VALUES (
                CAST(:tenant_id AS UUID),
                :cnpj_fk,
                :tabela_rubrica,
                :inicio_validade,
                :termino_validade,
                :descricao_rubrica,
                :natureza_rubrica,
                :tipo_rubrica,
                :incidencia_cp,
                :incidencia_ir,
                :incidencia_fgts,
                :data_recepcao,
                :acao,
                :codigo,
                :descricao,
                :natureza
            )
            """
        )

        inserted = 0
        updated = 0

        with self.engine.begin() as conn:
            for row in rows:
                params = {
                    "tenant_id": tenant_id,
                    "cnpj_fk": cnpj_fk,
                    "tabela_rubrica": tabela_rubrica,
                    "inicio_validade": row.get("inicio_validade"),
                    "termino_validade": row.get("termino_validade"),
                    "descricao_rubrica": row.get("descricao_rubrica") or row.get("descricao") or row.get("codigo"),
                    "natureza_rubrica": row.get("natureza_rubrica") or row.get("natureza"),
                    "tipo_rubrica": row.get("tipo_rubrica") or "PROVENTO",
                    "incidencia_cp": row.get("incidencia_cp") or "11",
                    "incidencia_ir": row.get("incidencia_ir") or "11",
                    "incidencia_fgts": row.get("incidencia_fgts") or "11",
                    "data_recepcao": row.get("data_recepcao") or datetime.now(),
                    "acao": row.get("acao") or "ATIVA",
                    "codigo": row.get("codigo"),
                    "descricao": row.get("descricao") or row.get("descricao_rubrica") or row.get("codigo"),
                    "natureza": row.get("natureza") or row.get("natureza_rubrica"),
                }
                updated_rows = conn.execute(update_query, params).rowcount or 0
                if updated_rows > 0:
                    updated += 1
                    continue

                legacy_updated_rows = conn.execute(legacy_update_query, params).rowcount or 0
                if legacy_updated_rows > 0:
                    updated += 1
                    continue

                conn.execute(insert_query, params)
                inserted += 1

        return {"inserted": inserted, "updated": updated}

    def purge_stub_rubricas_for_tenant(self, *, tenant_id: str, cnpj_fk: str, tabela_rubrica: str) -> int:
        query = text(
            """
            DELETE FROM esocial_rubricas
            WHERE tenant_id = CAST(:tenant_id AS UUID)
              AND cnpj_fk = :cnpj_fk
              AND (:tabela_rubrica = '' OR COALESCE(tabela_rubrica, '') = :tabela_rubrica OR COALESCE(tabela_rubrica, '') = '')
              AND (
                  COALESCE(descricao_rubrica, '') LIKE 'Rubrica sincronizada %'
                  OR COALESCE(codigo, '') ~ '^R[0-9]{4,}$'
              )
            """
        )
        with self.engine.begin() as conn:
            deleted = conn.execute(
                query,
                {"tenant_id": tenant_id, "cnpj_fk": cnpj_fk, "tabela_rubrica": tabela_rubrica},
            ).rowcount or 0
        return int(deleted)

    def fetch_tenant_cnpj(self, tenant_id: str) -> str:
        query = text(
            """
            SELECT cnpj
            FROM tenants
            WHERE id = CAST(:tenant_id AS UUID)
            """
        )
        with self.engine.begin() as conn:
            value = conn.execute(query, {"tenant_id": tenant_id}).scalar_one_or_none()
        return str(value or "")

    def fetch_totalizadores(self, reference_period: str, limit: int = 200, offset: int = 0) -> list[dict]:
        if not self._table_exists("public.esocial_totalizadores"):
            return []

        query = text(
            """
            SELECT periodo,
                   total_bruto,
                   total_liquido
            FROM esocial_totalizadores
            WHERE periodo >= :reference_period
            ORDER BY periodo ASC
            LIMIT :limit
            OFFSET :offset
            """
        )
        with self.engine.begin() as conn:
            rows = conn.execute(
                query,
                {
                    "reference_period": reference_period,
                    "limit": max(1, min(limit, 2000)),
                    "offset": max(0, offset),
                },
            ).mappings().all()

        return [
            {
                "periodo": row.get("periodo"),
                "total_bruto": row.get("total_bruto"),
                "total_liquido": row.get("total_liquido"),
            }
            for row in rows
        ]

    def count_totalizadores(self, reference_period: str) -> int:
        if not self._table_exists("public.esocial_totalizadores"):
            return 0

        query = text(
            """
            SELECT COUNT(*)
            FROM esocial_totalizadores
            WHERE periodo >= :reference_period
            """
        )
        with self.engine.begin() as conn:
            total = conn.execute(query, {"reference_period": reference_period}).scalar_one()
        return int(total or 0)

    def fetch_gestao_folha(self, reference_period: str, limit: int = 200, offset: int = 0) -> list[dict]:
        if not self._table_exists("public.esocial_gestao_folha"):
            return []

        query = text(
            """
            SELECT competencia,
                   qtd_colaboradores,
                   status
            FROM esocial_gestao_folha
            WHERE competencia >= :reference_period
            ORDER BY competencia ASC
            LIMIT :limit
            OFFSET :offset
            """
        )
        with self.engine.begin() as conn:
            rows = conn.execute(
                query,
                {
                    "reference_period": reference_period,
                    "limit": max(1, min(limit, 2000)),
                    "offset": max(0, offset),
                },
            ).mappings().all()

        return [
            {
                "competencia": row.get("competencia"),
                "qtd_colaboradores": row.get("qtd_colaboradores"),
                "status": row.get("status"),
            }
            for row in rows
        ]

    def count_gestao_folha(self, reference_period: str) -> int:
        if not self._table_exists("public.esocial_gestao_folha"):
            return 0

        query = text(
            """
            SELECT COUNT(*)
            FROM esocial_gestao_folha
            WHERE competencia >= :reference_period
            """
        )
        with self.engine.begin() as conn:
            total = conn.execute(query, {"reference_period": reference_period}).scalar_one()
        return int(total or 0)