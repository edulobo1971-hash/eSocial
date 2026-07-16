from sqlalchemy import text
from sqlalchemy.engine import Engine


class Module1Repository:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self._ensure_preferences_table()

    def _ensure_preferences_table(self) -> None:
        create_table_query = text(
            """
            CREATE TABLE IF NOT EXISTS module1_user_preferences (
                user_id UUID PRIMARY KEY REFERENCES users_tenant(id) ON DELETE CASCADE,
                certificate_thumbprint TEXT NOT NULL,
                procuration_cnpj VARCHAR(14) NOT NULL,
                last_validation_status TEXT,
                validated_at TIMESTAMP NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMP NOT NULL DEFAULT NOW()
            )
            """
        )
        create_index_query = text(
            """
            CREATE INDEX IF NOT EXISTS idx_module1_preferences_updated_at
            ON module1_user_preferences (updated_at DESC)
            """
        )

        with self.engine.begin() as conn:
            conn.execute(create_table_query)
            conn.execute(create_index_query)

    def upsert_user_preferences(
        self,
        user_id: str,
        certificate_thumbprint: str,
        procuration_cnpj: str,
        validation_status: str,
    ) -> None:
        query = text(
            """
            INSERT INTO module1_user_preferences (
                user_id,
                certificate_thumbprint,
                procuration_cnpj,
                last_validation_status,
                validated_at,
                updated_at
            )
            VALUES (
                CAST(:user_id AS UUID),
                :certificate_thumbprint,
                :procuration_cnpj,
                :last_validation_status,
                NOW(),
                NOW()
            )
            ON CONFLICT (user_id) DO UPDATE
            SET certificate_thumbprint = EXCLUDED.certificate_thumbprint,
                procuration_cnpj = EXCLUDED.procuration_cnpj,
                last_validation_status = EXCLUDED.last_validation_status,
                validated_at = EXCLUDED.validated_at,
                updated_at = NOW()
            """
        )

        with self.engine.begin() as conn:
            conn.execute(
                query,
                {
                    "user_id": user_id,
                    "certificate_thumbprint": certificate_thumbprint.strip().upper(),
                    "procuration_cnpj": procuration_cnpj.strip(),
                    "last_validation_status": validation_status,
                },
            )

    def get_user_preferences(self, user_id: str) -> dict | None:
        query = text(
            """
            SELECT certificate_thumbprint,
                   procuration_cnpj,
                   last_validation_status,
                   validated_at,
                   updated_at
            FROM module1_user_preferences
            WHERE user_id = CAST(:user_id AS UUID)
            """
        )

        with self.engine.begin() as conn:
            row = conn.execute(query, {"user_id": user_id}).mappings().one_or_none()

        return dict(row) if row else None
