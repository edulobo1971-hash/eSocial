from fastapi import APIRouter, Depends, Query

from app.core.db import get_engine
from app.modules.notificacoes.provider import build_provider
from app.modules.notificacoes.repository import EmailOutboxRepository
from app.modules.notificacoes.use_cases import process_pending, queue_activation_token
from app.schemas.notificacoes import (
    ProcessPendingResponse,
    QueueActivationTokenRequest,
    QueueActivationTokenResponse,
)

router = APIRouter(prefix="/api/notificacoes", tags=["notificacoes"])


def get_repository() -> EmailOutboxRepository:
    return EmailOutboxRepository(get_engine())


@router.post("/token-ativacao", response_model=QueueActivationTokenResponse)
def queue_activation_token_route(
    payload: QueueActivationTokenRequest,
    repository: EmailOutboxRepository = Depends(get_repository),
) -> QueueActivationTokenResponse:
    outbox_id = queue_activation_token(repository, payload)
    return QueueActivationTokenResponse(
        outbox_id=outbox_id,
        status="PENDING",
        correlation_id=payload.correlation_id,
    )


@router.post("/worker/process-pending", response_model=ProcessPendingResponse)
def process_pending_route(
    limit: int = Query(default=20, ge=1, le=200),
    repository: EmailOutboxRepository = Depends(get_repository),
) -> ProcessPendingResponse:
    provider = build_provider()
    result = process_pending(repository=repository, provider=provider, limit=limit)
    return ProcessPendingResponse(**result)
