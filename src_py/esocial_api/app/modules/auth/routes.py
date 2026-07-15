import secrets
from datetime import datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.db import get_engine
from app.modules.auth.repository import FirstAccessRepository
from app.modules.auth.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.modules.notificacoes.models import OutboxEmail
from app.modules.notificacoes.repository import EmailOutboxRepository
from app.modules.notificacoes.use_cases import queue_activation_token
from app.schemas.auth import (
    FirstAccessApprovalResponse,
    FirstAccessRequestCreate,
    FirstAccessRequestCreated,
    FirstAccessPendingItem,
    FirstAccessPendingListResponse,
)
from app.schemas.login import (
    ActivateAccountRequest,
    ActivateAccountResponse,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    LoginResponse,
    MeResponse,
    ResetPasswordRequest,
    ResetPasswordResponse,
    TenantUserItem,
    TenantUsersResponse,
)
from app.schemas.notificacoes import QueueActivationTokenRequest

router = APIRouter(prefix="/api/auth", tags=["auth"])


def get_first_access_repository() -> FirstAccessRepository:
    return FirstAccessRepository(get_engine())


def get_outbox_repository() -> EmailOutboxRepository:
    return EmailOutboxRepository(get_engine())


def _extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="Token ausente")
    prefix = "Bearer "
    if not authorization.startswith(prefix):
        raise HTTPException(status_code=401, detail="Formato de token invalido")
    return authorization[len(prefix) :]


@router.post("/primeiro-acesso", response_model=FirstAccessRequestCreated)
def create_first_access_request(
    payload: FirstAccessRequestCreate,
    repository: FirstAccessRepository = Depends(get_first_access_repository),
    outbox_repository: EmailOutboxRepository = Depends(get_outbox_repository),
) -> FirstAccessRequestCreated:
    try:
        created = repository.create_request(payload)
    except IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail="Ja existe solicitacao pendente para este CNPJ e email corporativo",
        ) from exc

    # Solicita aprovacao operacional na caixa definida (ex.: mcap@mcap.com.br).
    outbox_repository.insert(
        OutboxEmail(
            tenant_id="00000000-0000-0000-0000-000000000000",
            event_type="PRIMEIRO_ACESSO_APROVACAO",
            to_email=settings.approval_inbox_email,
            from_email=settings.email_from_default,
            subject="Pedido de aprovacao - primeiro acesso",
            template_name="primeiro_acesso_aprovacao",
            payload_json={
                "request_id": int(created["id"]),
                "cnpj": payload.cnpj,
                "company_name": payload.company_name,
                "responsible_name": payload.responsible_name,
                "cpf": payload.cpf,
                "corporate_email": str(payload.corporate_email),
            },
            correlation_id=f"primeiro-acesso-aprovacao-{created['id']}",
        )
    )

    return FirstAccessRequestCreated(
        request_id=int(created["id"]),
        status=created["status"],
        corporate_email=created["corporate_email"],
    )


@router.get("/primeiro-acesso/pendentes", response_model=FirstAccessPendingListResponse)
def list_pending_first_access_requests(
    authorization: str | None = Header(default=None),
    repository: FirstAccessRepository = Depends(get_first_access_repository),
) -> FirstAccessPendingListResponse:
    token = _extract_bearer_token(authorization)
    try:
        payload = decode_access_token(token)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=401, detail="Token invalido ou expirado") from exc

    if str(payload.get("role", "")).upper() != "ADMIN":
        raise HTTPException(status_code=403, detail="Acesso permitido somente para ADMIN")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Token invalido")

    user = repository.get_user_by_id(str(user_id))
    if user is None or user.get("status") != "ATIVO":
        raise HTTPException(status_code=403, detail="Usuario sem permissao para aprovar solicitacoes")

    items_raw = repository.list_pending_requests(limit=100)
    items = [
        FirstAccessPendingItem(
            request_id=int(item["request_id"]),
            cnpj=item["cnpj"],
            company_name=item["company_name"],
            responsible_name=item["responsible_name"],
            cpf=item["cpf"],
            corporate_email=item["corporate_email"],
            created_at=item["created_at"],
        )
        for item in items_raw
    ]

    return FirstAccessPendingListResponse(items=items, total=len(items))


@router.post("/primeiro-acesso/{request_id}/aprovar", response_model=FirstAccessApprovalResponse)
def approve_first_access_request(
    request_id: int,
    repository: FirstAccessRepository = Depends(get_first_access_repository),
    outbox_repository: EmailOutboxRepository = Depends(get_outbox_repository),
) -> FirstAccessApprovalResponse:
    try:
        approved = repository.approve_request(request_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if not approved.get("tenant_id") or not approved.get("user_id"):
        raise HTTPException(
            status_code=409,
            detail="Solicitacao ja aprovada anteriormente sem contexto completo para reenvio automatico",
        )

    token_plain = secrets.token_urlsafe(18)
    expires_at = datetime.now() + timedelta(minutes=30)
    correlation_id = (
        f"primeiro-acesso-{request_id}-{int(datetime.now().timestamp())}-{secrets.token_hex(4)}"
    )

    repository.create_activation_token(
        user_id=approved["user_id"],
        corporate_email=approved["corporate_email"],
        token_plain=token_plain,
        token_type="FIRST_ACCESS",
        expires_at=expires_at,
    )

    outbox_id = queue_activation_token(
        repository=outbox_repository,
        request=QueueActivationTokenRequest(
            tenant_id=UUID(approved["tenant_id"]),
            corporate_email=approved["corporate_email"],
            token_plain=token_plain,
            expires_at=expires_at,
            correlation_id=correlation_id,
        ),
    )

    return FirstAccessApprovalResponse(
        request_id=int(approved["id"]),
        tenant_id=UUID(approved["tenant_id"]),
        user_id=UUID(approved["user_id"]),
        status=approved["status"],
        token_email=approved["corporate_email"],
        outbox_id=outbox_id,
        debug_token=token_plain if settings.email_provider.lower() == "stub" else None,
    )


@router.post("/ativar-conta", response_model=ActivateAccountResponse)
def activate_account(
    payload: ActivateAccountRequest,
    repository: FirstAccessRepository = Depends(get_first_access_repository),
) -> ActivateAccountResponse:
    try:
        activated = repository.activate_account(
            token_plain=payload.token_plain,
            password_hash=hash_password(payload.password),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return ActivateAccountResponse(
        user_id=UUID(activated["user_id"]),
        corporate_email=activated["corporate_email"],
        status=activated["status"],
    )


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    repository: FirstAccessRepository = Depends(get_first_access_repository),
) -> LoginResponse:
    user = repository.get_user_by_email(str(payload.corporate_email))
    if user is None:
        raise HTTPException(status_code=401, detail="Credenciais invalidas")
    if user.get("status") != "ATIVO":
        raise HTTPException(status_code=403, detail="Usuario inativo")
    if not user.get("password_hash"):
        raise HTTPException(status_code=403, detail="Conta ainda nao ativada")
    if not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Credenciais invalidas")

    repository.mark_last_login(user["user_id"])
    token = create_access_token(
        subject=user["user_id"],
        tenant_id=user["tenant_id"],
        role=user["role"],
    )

    return LoginResponse(
        access_token=token,
        user_id=UUID(user["user_id"]),
        tenant_id=UUID(user["tenant_id"]),
        role=user["role"],
        corporate_email=user["corporate_email"],
        full_name=user["full_name"],
    )


@router.post("/esqueci-senha", response_model=ForgotPasswordResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    repository: FirstAccessRepository = Depends(get_first_access_repository),
    outbox_repository: EmailOutboxRepository = Depends(get_outbox_repository),
) -> ForgotPasswordResponse:
    user = repository.get_active_user_by_email(str(payload.corporate_email))
    # Evita enumeracao de usuarios: resposta padrao mesmo quando nao existe conta ativa.
    if user is None:
        return ForgotPasswordResponse(
            corporate_email=payload.corporate_email,
            message="Se o email estiver cadastrado, voce recebera instrucoes de redefinicao.",
            debug_token=None,
        )

    token_plain = secrets.token_urlsafe(18)
    expires_at = datetime.now() + timedelta(minutes=30)
    correlation_id = (
        f"password-reset-{user['user_id']}-{int(datetime.now().timestamp())}-{secrets.token_hex(4)}"
    )

    repository.create_activation_token(
        user_id=user["user_id"],
        corporate_email=user["corporate_email"],
        token_plain=token_plain,
        token_type="PASSWORD_RESET",
        expires_at=expires_at,
    )

    outbox_repository.insert(
        OutboxEmail(
            tenant_id=user["tenant_id"],
            event_type="TOKEN_REDEFINICAO_SENHA",
            to_email=user["corporate_email"],
            from_email=settings.email_from_default,
            subject="Token de redefinicao de senha",
            template_name="token_redefinicao_senha",
            payload_json={
                "token_masked": f"***{token_plain[-3:]}",
                "expires_at": expires_at.isoformat(),
                "email_confirmed": user["corporate_email"],
            },
            correlation_id=correlation_id,
        )
    )

    return ForgotPasswordResponse(
        corporate_email=payload.corporate_email,
        message="Se o email estiver cadastrado, voce recebera instrucoes de redefinicao.",
        debug_token=token_plain if settings.email_provider.lower() == "stub" else None,
    )


@router.post("/redefinir-senha", response_model=ResetPasswordResponse)
def reset_password(
    payload: ResetPasswordRequest,
    repository: FirstAccessRepository = Depends(get_first_access_repository),
) -> ResetPasswordResponse:
    try:
        updated = repository.reset_password(
            token_plain=payload.token_plain,
            new_password=payload.new_password,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return ResetPasswordResponse(
        user_id=UUID(updated["user_id"]),
        corporate_email=updated["corporate_email"],
        status=updated["status"],
        message="Senha redefinida com sucesso",
    )


@router.get("/me", response_model=MeResponse)
def me(
    authorization: str | None = Header(default=None),
    repository: FirstAccessRepository = Depends(get_first_access_repository),
) -> MeResponse:
    token = _extract_bearer_token(authorization)
    try:
        payload = decode_access_token(token)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=401, detail="Token invalido ou expirado") from exc

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Token invalido")

    user = repository.get_user_by_id(str(user_id))
    if user is None:
        raise HTTPException(status_code=401, detail="Usuario nao encontrado")
    if user.get("status") != "ATIVO":
        raise HTTPException(status_code=403, detail="Usuario inativo")

    return MeResponse(
        user_id=UUID(user["user_id"]),
        tenant_id=UUID(user["tenant_id"]),
        role=user["role"],
        corporate_email=user["corporate_email"],
        full_name=user["full_name"],
    )


@router.get("/tenant-users", response_model=TenantUsersResponse)
def tenant_users(
    authorization: str | None = Header(default=None),
    repository: FirstAccessRepository = Depends(get_first_access_repository),
) -> TenantUsersResponse:
    token = _extract_bearer_token(authorization)
    try:
        payload = decode_access_token(token)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=401, detail="Token invalido ou expirado") from exc

    tenant_id = payload.get("tenant_id")
    if not tenant_id:
        raise HTTPException(status_code=401, detail="Token invalido")

    items_raw = repository.list_users_by_tenant(str(tenant_id))
    items = [
        TenantUserItem(
            user_id=UUID(item["user_id"]),
            corporate_email=item["corporate_email"],
            full_name=item["full_name"],
            role=item["role"],
            status=item["status"],
        )
        for item in items_raw
    ]
    return TenantUsersResponse(items=items, total=len(items))
