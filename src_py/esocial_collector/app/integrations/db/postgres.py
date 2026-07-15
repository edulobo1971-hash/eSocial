from collections.abc import Iterable

from sqlalchemy import create_engine, text


class PostgresRepository:
    def __init__(self, database_url: str) -> None:
        self.engine = create_engine(database_url, future=True)

    def upsert_rubricas(self, rows: Iterable[dict]) -> None:
        query = text(
            """
            INSERT INTO esocial_rubricas (codigo, descricao, natureza)
            VALUES (:codigo, :descricao, :natureza)
            ON CONFLICT (codigo) DO UPDATE
            SET descricao = EXCLUDED.descricao,
                natureza = EXCLUDED.natureza,
                updated_at = NOW()
            """
        )
        with self.engine.begin() as conn:
            conn.execute(query, list(rows))

    def upsert_totalizadores(self, rows: Iterable[dict]) -> None:
        query = text(
            """
            INSERT INTO esocial_totalizadores (periodo, total_bruto, total_liquido)
            VALUES (:periodo, :total_bruto, :total_liquido)
            ON CONFLICT (periodo) DO UPDATE
            SET total_bruto = EXCLUDED.total_bruto,
                total_liquido = EXCLUDED.total_liquido,
                updated_at = NOW()
            """
        )
        with self.engine.begin() as conn:
            conn.execute(query, list(rows))

    def upsert_gestao_folha(self, rows: Iterable[dict]) -> None:
        query = text(
            """
            INSERT INTO esocial_gestao_folha (competencia, qtd_colaboradores, status)
            VALUES (:competencia, :qtd_colaboradores, :status)
            ON CONFLICT (competencia) DO UPDATE
            SET qtd_colaboradores = EXCLUDED.qtd_colaboradores,
                status = EXCLUDED.status,
                updated_at = NOW()
            """
        )
        with self.engine.begin() as conn:
            conn.execute(query, list(rows))
