from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class QueueActivationTokenRequest(BaseModel):
    tenant_id: UUID
    corporate_email: EmailStr
    token_plain: str = Field(min_length=6, max_length=128)
    expires_at: datetime
    correlation_id: str = Field(min_length=3, max_length=100)


class QueueActivationTokenResponse(BaseModel):
    outbox_id: int
    status: str
    correlation_id: str


class ProcessPendingResponse(BaseModel):
    processed: int
    sent: int
    retried: int
    failed: int
    model_config = ConfigDict(extra="forbid")
