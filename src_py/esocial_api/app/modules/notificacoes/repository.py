import json
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.modules.notificacoes.models import OutboxEmail


class EmailOutboxRepository:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def insert(self, email: OutboxEmail) -> int:
        query = text(
            """
            INSERT INTO email_outbox (
                tenant_id,
                event_type,
                to_email,
                from_email,
                subject,
                template_name,
                payload_json,
                correlation_id,
                status,
                attempts,
                next_attempt_at
            )
            VALUES (
                CAST(:tenant_id AS UUID),
                :event_type,
                :to_email,
                :from_email,
                :subject,
                :template_name,
                CAST(:payload_json AS JSONB),
                :correlation_id,
                :status,
                :attempts,
                COALESCE(:next_attempt_at, NOW())
            )
            RETURNING id
            """
        )
        params = {
            "tenant_id": email.tenant_id,
            "event_type": email.event_type,
            "to_email": email.to_email,
            "from_email": email.from_email,
            "subject": email.subject,
            "template_name": email.template_name,
            "payload_json": json.dumps(email.payload_json),
            "correlation_id": email.correlation_id,
            "status": email.status,
            "attempts": email.attempts,
            "next_attempt_at": email.next_attempt_at,
        }
        with self.engine.begin() as conn:
            outbox_id = conn.execute(query, params).scalar_one()
        return int(outbox_id)

    def fetch_pending(self, limit: int = 20) -> list[OutboxEmail]:
        query = text(
            """
            WITH claimed AS (
                SELECT id
                FROM email_outbox
                WHERE status IN ('PENDING', 'RETRY')
                  AND next_attempt_at <= NOW()
                ORDER BY next_attempt_at ASC, id ASC
                LIMIT :limit
                FOR UPDATE SKIP LOCKED
            )
            UPDATE email_outbox eo
            SET status = 'PROCESSING',
                updated_at = NOW()
            FROM claimed
            WHERE eo.id = claimed.id
            RETURNING
                eo.id,
                eo.tenant_id::text AS tenant_id,
                eo.event_type,
                eo.to_email,
                eo.from_email,
                eo.subject,
                eo.template_name,
                eo.payload_json,
                eo.correlation_id,
                eo.status,
                eo.attempts,
                eo.next_attempt_at
            """
        )
        with self.engine.begin() as conn:
            rows = conn.execute(query, {"limit": limit}).mappings().all()

        items: list[OutboxEmail] = []
        for row in rows:
            items.append(
                OutboxEmail(
                    id=int(row["id"]),
                    tenant_id=row["tenant_id"],
                    event_type=row["event_type"],
                    to_email=row["to_email"],
                    from_email=row["from_email"],
                    subject=row["subject"],
                    template_name=row["template_name"],
                    payload_json=dict(row["payload_json"]),
                    correlation_id=row["correlation_id"],
                    status=row["status"],
                    attempts=int(row["attempts"]),
                    next_attempt_at=row["next_attempt_at"],
                )
            )
        return items

    def mark_sent(self, outbox_id: int, provider_message_id: str) -> None:
        query = text(
            """
            UPDATE email_outbox
            SET status = 'SENT',
                provider_message_id = :provider_message_id,
                attempts = attempts + 1,
                sent_at = NOW(),
                updated_at = NOW(),
                last_error = NULL
            WHERE id = :id
            """
        )
        with self.engine.begin() as conn:
            conn.execute(query, {"id": outbox_id, "provider_message_id": provider_message_id})

    def mark_retry(self, outbox_id: int, next_attempt_at: datetime, error_text: str) -> None:
        query = text(
            """
            UPDATE email_outbox
            SET status = 'RETRY',
                attempts = attempts + 1,
                next_attempt_at = :next_attempt_at,
                last_error = :last_error,
                updated_at = NOW()
            WHERE id = :id
            """
        )
        with self.engine.begin() as conn:
            conn.execute(
                query,
                {
                    "id": outbox_id,
                    "next_attempt_at": next_attempt_at,
                    "last_error": error_text,
                },
            )

    def mark_failed_and_dead_letter(self, item: OutboxEmail, error_text: str) -> None:
        update_query = text(
            """
            UPDATE email_outbox
            SET status = 'FAILED',
                attempts = attempts + 1,
                last_error = :last_error,
                updated_at = NOW()
            WHERE id = :id
            """
        )
        dlq_query = text(
            """
            INSERT INTO email_dead_letter (
                outbox_id,
                tenant_id,
                to_email,
                subject,
                payload_json,
                failure_reason
            )
            VALUES (
                :outbox_id,
                CAST(:tenant_id AS UUID),
                :to_email,
                :subject,
                CAST(:payload_json AS JSONB),
                :failure_reason
            )
            """
        )
        with self.engine.begin() as conn:
            conn.execute(update_query, {"id": item.id, "last_error": error_text})
            conn.execute(
                dlq_query,
                {
                    "outbox_id": item.id,
                    "tenant_id": item.tenant_id,
                    "to_email": item.to_email,
                    "subject": item.subject,
                    "payload_json": json.dumps(item.payload_json),
                    "failure_reason": error_text,
                },
            )
