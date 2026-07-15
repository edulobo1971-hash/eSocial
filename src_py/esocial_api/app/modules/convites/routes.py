import secrets
from datetime import datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.db import get_engine
from app.modules.auth.security import hash_password
from app.modules.convites.repository import InviteRepository
from app.modules.notificacoes.models import OutboxEmail
from app.modules.notificacoes.repository import EmailOutboxRepository
from app.schemas.convites import (
    InviteAcceptRequest,
    InviteAcceptResponse,
    InviteCreateRequest,
    InviteCreateResponse,
)

router = APIRouter(prefix="/api/convites", tags=["convites"])


def get_invite_repository() -> InviteRepository:
    return InviteRepository(get_engine())


def get_outbox_repository() -> EmailOutboxRepository:
    return EmailOutboxRepository(get_engine())


@router.post("", response_model=InviteCreateResponse)
def create_invite(
    payload: InviteCreateRequest,
    repository: InviteRepository = Depends(get_invite_repository),
    outbox_repository: EmailOutboxRepository = Depends(get_outbox_repository),
) -> InviteCreateResponse:
    try:
        tenant_id = repository.validate_admin_and_get_tenant(str(payload.admin_user_id))
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    token_plain = secrets.token_urlsafe(20)
    expires_at = datetime.now() + timedelta(hours=24)

    try:
        invite = repository.create_invite(payload, tenant_id=tenant_id, token_plain=token_plain, expires_at=expires_at)
    except IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail="Ja existe convite pendente para este email no tenant",
        ) from exc

    token_masked = f"***{token_plain[-3:]}" if len(token_plain) >= 3 else "***"
    outbox_id = outbox_repository.insert(
        OutboxEmail(
            tenant_id=tenant_id,
            event_type="CONVITE_USUARIO",
            to_email=str(payload.corporate_email),
            from_email=settings.email_from_default,
            subject="Convite para acesso ao sistema",
            template_name="convite_usuario",
            payload_json={
                "token_masked": token_masked,
                "expires_at": expires_at.isoformat(),
                "email_confirmed": str(payload.corporate_email),
            },
            correlation_id=f"convite-{invite['id']}-{int(datetime.now().timestamp())}",
        )
    )

    return InviteCreateResponse(
        invite_id=int(invite["id"]),
        tenant_id=UUID(invite["tenant_id"]),
        corporate_email=invite["corporate_email"],
        status=invite["status"],
        outbox_id=outbox_id,
        debug_token=token_plain if settings.email_provider.lower() == "stub" else None,
    )


@router.post("/aceitar", response_model=InviteAcceptResponse)
def accept_invite(
    payload: InviteAcceptRequest,
    repository: InviteRepository = Depends(get_invite_repository),
) -> InviteAcceptResponse:
    try:
        accepted = repository.accept_invite(
            token_plain=payload.token_plain,
            cpf=payload.cpf,
            password_hash=hash_password(payload.password),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return InviteAcceptResponse(
        invite_id=accepted["invite_id"],
        tenant_id=UUID(accepted["tenant_id"]),
        user_id=UUID(accepted["user_id"]),
        status=accepted["status"],
        accepted_at=accepted["accepted_at"],
    )
