from app.modules.notificacoes.models import OutboxEmail
from app.modules.notificacoes.provider import EmailProvider
from app.modules.notificacoes.service import EmailDispatchService


class EmailWorker:
    """Worker basico para processar itens pendentes da outbox.

    Integracao com banco e locking sera adicionada na fase de implementacao.
    """

    def __init__(self, service_provider: EmailProvider) -> None:
        self.service = EmailDispatchService(provider=service_provider)

    def process_item(self, item: OutboxEmail) -> dict:
        try:
            status, provider_message_id = self.service.send_once(item, item.payload_json)
            return {
                "status": status,
                "provider_message_id": provider_message_id,
                "next_attempt_at": None,
                "last_error": None,
            }
        except Exception as exc:  # noqa: BLE001
            next_retry = self.service.schedule_next_retry(item.attempts + 1)
            return {
                "status": "RETRY" if item.attempts + 1 < self.service.max_attempts else "FAILED",
                "provider_message_id": None,
                "next_attempt_at": next_retry,
                "last_error": str(exc),
            }
