from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.db import get_engine
from app.modules.auth.repository import FirstAccessRepository
from app.modules.auth.security import decode_access_token

router = APIRouter(prefix="/api/modulo1", tags=["modulo1"])


class Module1StatusResponse(BaseModel):
    module: str
    status: str
    features: list[str]
    notes: list[str]
    model_config = ConfigDict(extra="forbid")


class Module1ValidateAccessRequest(BaseModel):
    certificate_alias: str = Field(min_length=3, max_length=200)
    procuration_cnpj: str = Field(min_length=14, max_length=14)


class Module1ValidateAccessResponse(BaseModel):
    status: str
    message: str
    checks: dict[str, bool]
    next_steps: list[str]
    model_config = ConfigDict(extra="forbid")


def get_first_access_repository() -> FirstAccessRepository:
    return FirstAccessRepository(get_engine())


def _extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="Token ausente")
    prefix = "Bearer "
    if not authorization.startswith(prefix):
        raise HTTPException(status_code=401, detail="Formato de token invalido")
    return authorization[len(prefix) :]


def _require_active_user(
    authorization: str | None,
    repository: FirstAccessRepository,
) -> dict:
    token = _extract_bearer_token(authorization)
    try:
        payload = decode_access_token(token)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=401, detail="Token invalido ou expirado") from exc

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Token invalido")

    user = repository.get_user_by_id(str(user_id))
    if user is None or user.get("status") != "ATIVO":
        raise HTTPException(status_code=403, detail="Usuario inativo")
    return user


@router.get("/status", response_model=Module1StatusResponse)
def module1_status(
    authorization: str | None = Header(default=None),
    repository: FirstAccessRepository = Depends(get_first_access_repository),
) -> Module1StatusResponse:
    _require_active_user(authorization, repository)
    return Module1StatusResponse(
        module="MODULO_1_CERTIFICADO_PROCURACOES",
        status="PRONTO_PARA_HOMOLOGACAO",
        features=[
            "escolha_certificado_digital",
            "selecao_procuracao_por_cnpj",
            "trilha_operacional_no_painel",
        ],
        notes=[
            "Integracao real com cert store Windows sera conectada na proxima etapa.",
            "Fluxo atual: escolher certificado e selecionar procuracao por CNPJ.",
        ],
    )


@router.post("/validar-acesso", response_model=Module1ValidateAccessResponse)
def module1_validate_access(
    payload: Module1ValidateAccessRequest,
    authorization: str | None = Header(default=None),
    repository: FirstAccessRepository = Depends(get_first_access_repository),
) -> Module1ValidateAccessResponse:
    _require_active_user(authorization, repository)

    cnpj_ok = payload.procuration_cnpj.isdigit() and len(payload.procuration_cnpj) == 14
    alias_ok = len(payload.certificate_alias.strip()) >= 3

    checks = {
        "certificate_selected_ok": alias_ok,
        "procuration_cnpj_ok": cnpj_ok,
    }

    if all(checks.values()):
        return Module1ValidateAccessResponse(
            status="VALIDADO_FLUXO_DIRETO",
            message="Fluxo validado: certificado selecionado e procuracao por CNPJ informada.",
            checks=checks,
            next_steps=[
                "Conectar leitura do certificado no cert store do Windows.",
                "Executar validacao real de escopo da procuracao no CNPJ informado.",
            ],
        )

    return Module1ValidateAccessResponse(
        status="INVALIDO",
        message="Falha na validacao do fluxo. Revise certificado selecionado e CNPJ da procuracao.",
        checks=checks,
        next_steps=[
            "Corrigir os campos marcados como invalidos.",
            "Reexecutar validacao do fluxo de acesso direto.",
        ],
    )
