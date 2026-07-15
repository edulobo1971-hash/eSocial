from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class InviteCreateRequest(BaseModel):
    admin_user_id: UUID
    corporate_email: EmailStr
    full_name: str = Field(min_length=3, max_length=200)
    role: str = Field(default="USER", min_length=4, max_length=30)


class InviteCreateResponse(BaseModel):
    invite_id: int
    tenant_id: UUID
    corporate_email: EmailStr
    status: str
    outbox_id: int
    debug_token: str | None = None
    model_config = ConfigDict(extra="forbid")


class InviteAcceptRequest(BaseModel):
    token_plain: str = Field(min_length=8, max_length=128)
    cpf: str = Field(min_length=11, max_length=11)
    password: str = Field(min_length=8, max_length=128)


class InviteAcceptResponse(BaseModel):
    invite_id: int
    tenant_id: UUID
    user_id: UUID
    status: str
    accepted_at: datetime
    model_config = ConfigDict(extra="forbid")
