from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class FirstAccessRequestCreate(BaseModel):
    cnpj: str = Field(min_length=14, max_length=14)
    company_name: str = Field(min_length=3, max_length=200)
    responsible_name: str = Field(min_length=3, max_length=200)
    cpf: str = Field(min_length=11, max_length=11)
    corporate_email: EmailStr


class FirstAccessRequestCreated(BaseModel):
    request_id: int
    status: str
    corporate_email: EmailStr


class FirstAccessApprovalResponse(BaseModel):
    request_id: int
    tenant_id: UUID
    user_id: UUID
    status: str
    token_email: EmailStr
    outbox_id: int
    debug_token: str | None = None
    model_config = ConfigDict(extra="forbid")


class FirstAccessRequestRow(BaseModel):
    id: int
    cnpj: str
    company_name: str
    responsible_name: str
    cpf: str
    corporate_email: EmailStr
    status: str
    tenant_id: UUID | None = None
    user_id: UUID | None = None
    created_at: datetime
    approved_at: datetime | None = None


class FirstAccessPendingItem(BaseModel):
    request_id: int
    cnpj: str
    company_name: str
    responsible_name: str
    cpf: str
    corporate_email: EmailStr
    created_at: datetime
    model_config = ConfigDict(extra="forbid")


class FirstAccessPendingListResponse(BaseModel):
    items: list[FirstAccessPendingItem]
    total: int
    model_config = ConfigDict(extra="forbid")
