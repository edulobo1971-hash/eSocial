from datetime import datetime

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.modules.auth.security import hash_password, hash_token, verify_password
from app.schemas.auth import FirstAccessRequestCreate


PASSWORD_RESET_COOLDOWN_MINUTES = 15


class FirstAccessRepository:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self._ensure_password_history_table()

    def _ensure_password_history_table(self) -> None:
        create_table_query = text(
            """
            CREATE TABLE IF NOT EXISTS user_password_history (
                id BIGSERIAL PRIMARY KEY,
                user_id UUID NOT NULL REFERENCES users_tenant(id) ON DELETE CASCADE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT NOW()
            )
            """
        )
        create_index_query = text(
            """
            CREATE INDEX IF NOT EXISTS idx_user_password_history_user_created
            ON user_password_history (user_id, created_at DESC)
            """
        )
        with self.engine.begin() as conn:
            conn.execute(create_table_query)
            conn.execute(create_index_query)

    def create_request(self, payload: FirstAccessRequestCreate) -> dict:
        query = text(
            """
            INSERT INTO first_access_requests (
                cnpj,
                company_name,
                responsible_name,
                cpf,
                corporate_email,
                status
            )
            VALUES (
                :cnpj,
                :company_name,
                :responsible_name,
                :cpf,
                :corporate_email,
                'PENDENTE'
            )
            RETURNING id, status, corporate_email
            """
        )
        with self.engine.begin() as conn:
            row = conn.execute(
                query,
                {
                    "cnpj": payload.cnpj,
                    "company_name": payload.company_name,
                    "responsible_name": payload.responsible_name,
                    "cpf": payload.cpf,
                    "corporate_email": str(payload.corporate_email).lower().strip(),
                },
            ).mappings().one()
        return dict(row)

    def approve_request(self, request_id: int) -> dict:
        select_request = text(
            """
            SELECT id, cnpj, company_name, responsible_name, cpf, corporate_email, status
            FROM first_access_requests
            WHERE id = :id
            """
        )
        create_tenant = text(
            """
            INSERT INTO tenants (cnpj, company_name, responsible_name)
            VALUES (:cnpj, :company_name, :responsible_name)
            ON CONFLICT (cnpj) DO UPDATE
            SET company_name = EXCLUDED.company_name,
                responsible_name = EXCLUDED.responsible_name
            RETURNING id
            """
        )
        create_user_admin = text(
            """
            INSERT INTO users_tenant (
                tenant_id,
                full_name,
                cpf,
                corporate_email,
                role,
                status
            )
            VALUES (
                CAST(:tenant_id AS UUID),
                :full_name,
                :cpf,
                :corporate_email,
                'ADMIN',
                'ATIVO'
            )
            ON CONFLICT (tenant_id, corporate_email) DO UPDATE
            SET full_name = EXCLUDED.full_name,
                cpf = EXCLUDED.cpf,
                role = 'ADMIN',
                status = 'ATIVO'
            RETURNING id
            """
        )
        update_request = text(
            """
            UPDATE first_access_requests
            SET status = 'APROVADO',
                tenant_id = CAST(:tenant_id AS UUID),
                user_id = CAST(:user_id AS UUID),
                approved_at = NOW()
            WHERE id = :id
            RETURNING id, status, tenant_id::text AS tenant_id, user_id::text AS user_id, corporate_email
            """
        )

        with self.engine.begin() as conn:
            row = conn.execute(select_request, {"id": request_id}).mappings().one_or_none()
            if row is None:
                raise ValueError("Solicitacao nao encontrada")
            if row["status"] == "APROVADO":
                return {
                    "id": int(row["id"]),
                    "status": "APROVADO",
                    "tenant_id": None,
                    "user_id": None,
                    "corporate_email": row["corporate_email"],
                }

            tenant_id = conn.execute(
                create_tenant,
                {
                    "cnpj": row["cnpj"],
                    "company_name": row["company_name"],
                    "responsible_name": row["responsible_name"],
                },
            ).scalar_one()

            user_id = conn.execute(
                create_user_admin,
                {
                    "tenant_id": str(tenant_id),
                    "full_name": row["responsible_name"],
                    "cpf": row["cpf"],
                    "corporate_email": str(row["corporate_email"]).lower().strip(),
                },
            ).scalar_one()

            updated = conn.execute(
                update_request,
                {
                    "id": request_id,
                    "tenant_id": str(tenant_id),
                    "user_id": str(user_id),
                },
            ).mappings().one()

        return dict(updated)

    def list_pending_requests(self, limit: int = 100) -> list[dict]:
        query = text(
            """
            SELECT id AS request_id,
                   cnpj,
                   company_name,
                   responsible_name,
                   cpf,
                   corporate_email,
                   created_at
            FROM first_access_requests
            WHERE status = 'PENDENTE'
            ORDER BY created_at ASC
            LIMIT :limit
            """
        )
        with self.engine.begin() as conn:
            rows = conn.execute(query, {"limit": max(1, min(limit, 500))}).mappings().all()
        return [dict(row) for row in rows]

    def create_activation_token(
        self,
        user_id: str,
        corporate_email: str,
        token_plain: str,
        token_type: str,
        expires_at: datetime,
    ) -> None:
        clear_pending_reset_tokens_query = text(
            """
            DELETE FROM auth_activation_tokens
            WHERE user_id = CAST(:user_id AS UUID)
              AND token_type = 'PASSWORD_RESET'
              AND status = 'PENDENTE'
            """
        )
        query = text(
            """
            INSERT INTO auth_activation_tokens (
                user_id,
                corporate_email,
                token_hash,
                token_type,
                status,
                expires_at
            )
            VALUES (
                CAST(:user_id AS UUID),
                :corporate_email,
                :token_hash,
                :token_type,
                'PENDENTE',
                :expires_at
            )
            """
        )
        with self.engine.begin() as conn:
            if token_type == "PASSWORD_RESET":
                conn.execute(clear_pending_reset_tokens_query, {"user_id": user_id})
            conn.execute(
                query,
                {
                    "user_id": user_id,
                    "corporate_email": corporate_email.lower().strip(),
                    "token_hash": hash_token(token_plain),
                    "token_type": token_type,
                    "expires_at": expires_at,
                },
            )

    def activate_account(self, token_plain: str, password_hash: str) -> dict:
        select_query = text(
            """
            SELECT id,
                   user_id::text AS user_id,
                   corporate_email,
                   status,
                   expires_at
            FROM auth_activation_tokens
            WHERE token_hash = :token_hash
            """
        )
        update_token_query = text(
            """
            UPDATE auth_activation_tokens
            SET status = 'USADO',
                used_at = NOW()
            WHERE id = :id
            """
        )
        update_user_query = text(
            """
            UPDATE users_tenant
            SET password_hash = :password_hash,
                status = 'ATIVO'
            WHERE id = CAST(:user_id AS UUID)
            RETURNING id::text AS user_id, corporate_email, status
            """
        )

        now_utc = datetime.now()
        with self.engine.begin() as conn:
            row = conn.execute(select_query, {"token_hash": hash_token(token_plain)}).mappings().one_or_none()
            if row is None:
                raise ValueError("Token de ativacao invalido")
            if row["status"] != "PENDENTE":
                raise ValueError("Token de ativacao ja utilizado")
            if row["expires_at"] < now_utc:
                raise ValueError("Token de ativacao expirado")

            conn.execute(update_token_query, {"id": row["id"]})
            user = conn.execute(
                update_user_query,
                {
                    "user_id": row["user_id"],
                    "password_hash": password_hash,
                },
            ).mappings().one()
        return dict(user)

    def get_user_by_email(self, corporate_email: str) -> dict | None:
        query = text(
            """
            SELECT id::text AS user_id,
                   tenant_id::text AS tenant_id,
                   role,
                   corporate_email,
                   full_name,
                   status,
                   password_hash
            FROM users_tenant
            WHERE lower(corporate_email) = lower(:corporate_email)
            """
        )
        with self.engine.begin() as conn:
            row = conn.execute(query, {"corporate_email": corporate_email.strip()}).mappings().one_or_none()
        return dict(row) if row else None

    def get_active_user_by_email(self, corporate_email: str) -> dict | None:
        query = text(
            """
            SELECT id::text AS user_id,
                   tenant_id::text AS tenant_id,
                   role,
                   corporate_email,
                   full_name,
                   status
            FROM users_tenant
            WHERE lower(corporate_email) = lower(:corporate_email)
              AND status = 'ATIVO'
            """
        )
        with self.engine.begin() as conn:
            row = conn.execute(query, {"corporate_email": corporate_email.strip()}).mappings().one_or_none()
        return dict(row) if row else None

    def mark_last_login(self, user_id: str) -> None:
        query = text(
            """
            UPDATE users_tenant
            SET last_login_at = NOW()
            WHERE id = CAST(:user_id AS UUID)
            """
        )
        with self.engine.begin() as conn:
            conn.execute(query, {"user_id": user_id})

    def reset_password(self, token_plain: str, new_password: str) -> dict:
        select_query = text(
            """
            SELECT id,
                   user_id::text AS user_id,
                   corporate_email,
                   status,
                   expires_at,
                   token_type
            FROM auth_activation_tokens
            WHERE token_hash = :token_hash
            """
        )
        select_user_query = text(
            """
            SELECT password_hash
            FROM users_tenant
            WHERE id = CAST(:user_id AS UUID)
            """
        )
        select_password_history_query = text(
            """
            SELECT password_hash
            FROM user_password_history
            WHERE user_id = CAST(:user_id AS UUID)
            ORDER BY created_at DESC
            LIMIT 24
            """
        )
        insert_password_history_query = text(
            """
            INSERT INTO user_password_history (user_id, password_hash)
            VALUES (CAST(:user_id AS UUID), :password_hash)
            """
        )
        select_recent_password_reset_query = text(
            """
            SELECT id
            FROM auth_activation_tokens
            WHERE user_id = CAST(:user_id AS UUID)
              AND token_type = 'PASSWORD_RESET'
              AND status = 'USADO'
              AND used_at IS NOT NULL
              AND used_at >= (NOW() - (:cooldown || ' minutes')::interval)
            LIMIT 1
            """
        )
        update_token_query = text(
            """
            UPDATE auth_activation_tokens
            SET status = 'USADO',
                used_at = NOW()
            WHERE id = :id
            """
        )
        update_user_query = text(
            """
            UPDATE users_tenant
            SET password_hash = :password_hash,
                status = 'ATIVO'
            WHERE id = CAST(:user_id AS UUID)
            RETURNING id::text AS user_id, corporate_email, status
            """
        )

        now_utc = datetime.now()
        with self.engine.begin() as conn:
            row = conn.execute(select_query, {"token_hash": hash_token(token_plain)}).mappings().one_or_none()
            if row is None:
                raise ValueError("Token de redefinicao invalido")
            if row["token_type"] != "PASSWORD_RESET":
                raise ValueError("Token informado nao e de redefinicao")
            if row["status"] != "PENDENTE":
                raise ValueError("Token de redefinicao ja utilizado")
            if row["expires_at"] < now_utc:
                raise ValueError("Token de redefinicao expirado")

            recent_reset = conn.execute(
                select_recent_password_reset_query,
                {
                    "user_id": row["user_id"],
                    "cooldown": PASSWORD_RESET_COOLDOWN_MINUTES,
                },
            ).one_or_none()
            if recent_reset is not None:
                raise ValueError(
                    f"Nova redefinicao bloqueada temporariamente. Aguarde {PASSWORD_RESET_COOLDOWN_MINUTES} minutos"
                )

            user_row = conn.execute(
                select_user_query,
                {"user_id": row["user_id"]},
            ).mappings().one_or_none()
            if user_row and user_row.get("password_hash") and verify_password(new_password, user_row["password_hash"]):
                raise ValueError("A nova senha nao pode ser igual a senha atual")

            history_rows = conn.execute(
                select_password_history_query,
                {"user_id": row["user_id"]},
            ).mappings().all()
            for hist in history_rows:
                history_hash = hist.get("password_hash")
                if history_hash and verify_password(new_password, history_hash):
                    raise ValueError("A nova senha nao pode reutilizar senha ja utilizada")

            new_password_hash = hash_password(new_password)

            current_hash = user_row.get("password_hash") if user_row else None
            if current_hash:
                conn.execute(
                    insert_password_history_query,
                    {
                        "user_id": row["user_id"],
                        "password_hash": current_hash,
                    },
                )

            conn.execute(update_token_query, {"id": row["id"]})
            user = conn.execute(
                update_user_query,
                {
                    "user_id": row["user_id"],
                    "password_hash": new_password_hash,
                },
            ).mappings().one()
        return dict(user)

    def get_user_by_id(self, user_id: str) -> dict | None:
        query = text(
            """
            SELECT id::text AS user_id,
                   tenant_id::text AS tenant_id,
                   role,
                   corporate_email,
                   full_name,
                   status
            FROM users_tenant
            WHERE id = CAST(:user_id AS UUID)
            """
        )
        with self.engine.begin() as conn:
            row = conn.execute(query, {"user_id": user_id}).mappings().one_or_none()
        return dict(row) if row else None

    def list_users_by_tenant(self, tenant_id: str) -> list[dict]:
        query = text(
            """
            SELECT id::text AS user_id,
                   corporate_email,
                   full_name,
                   role,
                   status
            FROM users_tenant
            WHERE tenant_id = CAST(:tenant_id AS UUID)
            ORDER BY created_at DESC
            """
        )
        with self.engine.begin() as conn:
            rows = conn.execute(query, {"tenant_id": tenant_id}).mappings().all()
        return [dict(row) for row in rows]
