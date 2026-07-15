import hashlib
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.schemas.convites import InviteCreateRequest


class InviteRepository:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def _hash_token(self, token_plain: str) -> str:
        return hashlib.sha256(token_plain.encode("utf-8")).hexdigest()

    def validate_admin_and_get_tenant(self, admin_user_id: str) -> str:
        query = text(
            """
            SELECT tenant_id::text AS tenant_id
            FROM users_tenant
            WHERE id = CAST(:admin_user_id AS UUID)
              AND role = 'ADMIN'
              AND status = 'ATIVO'
            """
        )
        with self.engine.begin() as conn:
            row = conn.execute(query, {"admin_user_id": admin_user_id}).mappings().one_or_none()
        if row is None:
            raise ValueError("Admin nao encontrado ou sem permissao")
        return str(row["tenant_id"])

    def create_invite(
        self,
        payload: InviteCreateRequest,
        tenant_id: str,
        token_plain: str,
        expires_at: datetime,
    ) -> dict:
        query = text(
            """
            INSERT INTO tenant_invites (
                tenant_id,
                invited_by_user_id,
                corporate_email,
                full_name,
                role,
                token_hash,
                status,
                expires_at
            )
            VALUES (
                CAST(:tenant_id AS UUID),
                CAST(:invited_by_user_id AS UUID),
                :corporate_email,
                :full_name,
                :role,
                :token_hash,
                'PENDENTE',
                :expires_at
            )
            RETURNING id, tenant_id::text AS tenant_id, corporate_email, status
            """
        )
        with self.engine.begin() as conn:
            row = conn.execute(
                query,
                {
                    "tenant_id": tenant_id,
                    "invited_by_user_id": str(payload.admin_user_id),
                    "corporate_email": str(payload.corporate_email).lower().strip(),
                    "full_name": payload.full_name.strip(),
                    "role": payload.role.upper().strip(),
                    "token_hash": self._hash_token(token_plain),
                    "expires_at": expires_at,
                },
            ).mappings().one()
        return dict(row)

    def accept_invite(self, token_plain: str, cpf: str, password_hash: str) -> dict:
        token_hash = self._hash_token(token_plain)
        now_utc = datetime.utcnow()

        select_query = text(
            """
            SELECT id,
                   tenant_id::text AS tenant_id,
                   corporate_email,
                   full_name,
                   role,
                   status,
                   expires_at
            FROM tenant_invites
            WHERE token_hash = :token_hash
            """
        )
        insert_user_query = text(
            """
            INSERT INTO users_tenant (
                tenant_id,
                full_name,
                cpf,
                corporate_email,
                role,
                status,
                password_hash
            )
            VALUES (
                CAST(:tenant_id AS UUID),
                :full_name,
                :cpf,
                :corporate_email,
                :role,
                'ATIVO',
                :password_hash
            )
            ON CONFLICT (tenant_id, corporate_email) DO UPDATE
            SET full_name = EXCLUDED.full_name,
                cpf = EXCLUDED.cpf,
                role = EXCLUDED.role,
                status = 'ATIVO',
                password_hash = EXCLUDED.password_hash
            RETURNING id::text AS user_id
            """
        )
        update_invite_query = text(
            """
            UPDATE tenant_invites
            SET status = 'ACEITO',
                accepted_at = NOW()
            WHERE id = :id
            RETURNING id, tenant_id::text AS tenant_id, status, accepted_at
            """
        )

        with self.engine.begin() as conn:
            invite = conn.execute(select_query, {"token_hash": token_hash}).mappings().one_or_none()
            if invite is None:
                raise ValueError("Convite invalido")
            if invite["status"] == "ACEITO":
                raise ValueError("Convite ja aceito")
            if invite["status"] != "PENDENTE":
                raise ValueError("Convite nao esta pendente")
            if invite["expires_at"] < now_utc:
                raise ValueError("Convite expirado")

            user_id = conn.execute(
                insert_user_query,
                {
                    "tenant_id": invite["tenant_id"],
                    "full_name": invite["full_name"],
                    "cpf": cpf,
                    "corporate_email": invite["corporate_email"],
                    "role": invite["role"],
                    "password_hash": password_hash,
                },
            ).scalar_one()

            updated = conn.execute(update_invite_query, {"id": invite["id"]}).mappings().one()

        return {
            "invite_id": int(updated["id"]),
            "tenant_id": updated["tenant_id"],
            "user_id": str(user_id),
            "status": updated["status"],
            "accepted_at": updated["accepted_at"],
        }
