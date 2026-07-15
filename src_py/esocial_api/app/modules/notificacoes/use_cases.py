import hashlib

from app.core.config import settings
from app.modules.notificacoes.models import OutboxEmail
from app.modules.notificacoes.provider import EmailProvider
from app.modules.notificacoes.repository import EmailOutboxRepository
from app.modules.notificacoes.worker import EmailWorker
from app.schemas.notificacoes import QueueActivationTokenRequest


def _mask_token(token_plain: str) -> str:
    visible = token_plain[-3:] if len(token_plain) >= 3 else token_plain
    return f"***{visible}"


def _hash_token(token_plain: str) -> str:
    return hashlib.sha256(token_plain.encode("utf-8")).hexdigest()


def queue_activation_token(
    repository: EmailOutboxRepository,
    request: QueueActivationTokenRequest,
) -> int:
    payload = {
        "token_masked": _mask_token(request.token_plain),
        "token_hash": _hash_token(request.token_plain),
        "expires_at": request.expires_at.isoformat(),
        "email_confirmed": str(request.corporate_email),
    }

    event = OutboxEmail(
        tenant_id=str(request.tenant_id),
        event_type="TOKEN_ATIVACAO",
        to_email=str(request.corporate_email),
        from_email=settings.email_from_default,
        subject="Token de ativacao",
        template_name="token_ativacao",
        payload_json=payload,
        correlation_id=request.correlation_id,
    )
    return repository.insert(event)


def process_pending(repository: EmailOutboxRepository, provider: EmailProvider, limit: int = 20) -> dict:
    worker = EmailWorker(service_provider=provider)
    pending_items = repository.fetch_pending(limit=limit)

    metrics = {"processed": 0, "sent": 0, "retried": 0, "failed": 0}

    for item in pending_items:
        result = worker.process_item(item)
        metrics["processed"] += 1

        if result["status"] == "SENT":
            repository.mark_sent(item.id or 0, result["provider_message_id"])
            metrics["sent"] += 1
        elif result["status"] == "RETRY":
            repository.mark_retry(item.id or 0, result["next_attempt_at"], result["last_error"] or "retry")
            metrics["retried"] += 1
        else:
            repository.mark_failed_and_dead_letter(item, result["last_error"] or "failed")
            metrics["failed"] += 1

    return metrics
