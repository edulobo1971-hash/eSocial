from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ActivateAccountRequest(BaseModel):
    token_plain: str = Field(min_length=8, max_length=128)
    password: str = Field(min_length=8, max_length=128)


class ActivateAccountResponse(BaseModel):
    user_id: UUID
    corporate_email: EmailStr
    status: str
    model_config = ConfigDict(extra="forbid")


class LoginRequest(BaseModel):
    corporate_email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: UUID
    tenant_id: UUID
    role: str
    corporate_email: EmailStr
    full_name: str
    model_config = ConfigDict(extra="forbid")


class ForgotPasswordRequest(BaseModel):
    corporate_email: EmailStr


class ForgotPasswordResponse(BaseModel):
    corporate_email: EmailStr
    message: str
    debug_token: str | None = None
    model_config = ConfigDict(extra="forbid")


class ResetPasswordRequest(BaseModel):
    token_plain: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class ResetPasswordResponse(BaseModel):
    user_id: UUID
    corporate_email: EmailStr
    status: str
    message: str
    model_config = ConfigDict(extra="forbid")


class MeResponse(BaseModel):
    user_id: UUID
    tenant_id: UUID
    role: str
    corporate_email: EmailStr
    full_name: str
    model_config = ConfigDict(extra="forbid")


class TenantUserItem(BaseModel):
    user_id: UUID
    corporate_email: EmailStr
    full_name: str
    role: str
    status: str
    model_config = ConfigDict(extra="forbid")


class TenantUsersResponse(BaseModel):
    items: list[TenantUserItem]
    total: int
    model_config = ConfigDict(extra="forbid")
