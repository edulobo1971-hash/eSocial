from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class OutboxEmail:
    tenant_id: str
    event_type: str
    to_email: str
    from_email: str
    subject: str
    template_name: str
    payload_json: dict[str, Any]
    correlation_id: str
    status: str = "PENDING"
    attempts: int = 0
    next_attempt_at: datetime | None = None
    id: int | None = None
