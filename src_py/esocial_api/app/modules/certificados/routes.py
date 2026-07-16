import json
import subprocess

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.db import get_engine
from app.modules.auth.repository import FirstAccessRepository
from app.modules.auth.security import decode_access_token
from app.modules.certificados.repository import Module1Repository

router = APIRouter(prefix="/api/modulo1", tags=["modulo1"])


class Module1StatusResponse(BaseModel):
    module: str
    status: str
    features: list[str]
    notes: list[str]
    remembered_selection: dict[str, str] | None = None
    model_config = ConfigDict(extra="forbid")


class CertificateItem(BaseModel):
    subject: str
    issuer: str
    thumbprint: str
    not_after: str
    has_private_key: bool
    model_config = ConfigDict(extra="forbid")


class CertificateListResponse(BaseModel):
    total: int
    items: list[CertificateItem]
    model_config = ConfigDict(extra="forbid")


class Module1ValidateAccessRequest(BaseModel):
    certificate_thumbprint: str = Field(min_length=8, max_length=128)
    procuration_cnpj: str = Field(default="", max_length=14)


class Module1ValidateAccessResponse(BaseModel):
    status: str
    message: str
    checks: dict[str, bool]
    next_steps: list[str]
    model_config = ConfigDict(extra="forbid")


def get_first_access_repository() -> FirstAccessRepository:
    return FirstAccessRepository(get_engine())


def get_module1_repository() -> Module1Repository:
    return Module1Repository(get_engine())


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


def _list_windows_certificates() -> list[dict]:
    ps_script = (
        "Get-ChildItem Cert:\\CurrentUser\\My | "
        "Select-Object Subject, Issuer, Thumbprint, NotAfter, HasPrivateKey | "
        "ForEach-Object { [PSCustomObject]@{ "
        "subject=$_.Subject; "
        "issuer=$_.Issuer; "
        "thumbprint=$_.Thumbprint; "
        "not_after=$_.NotAfter.ToString('s'); "
        "has_private_key=[bool]$_.HasPrivateKey "
        "} } | ConvertTo-Json -Depth 3"
    )

    result = None
    for shell in ["powershell", "pwsh"]:
        try:
            result = subprocess.run(  # noqa: S603
                [shell, "-NoProfile", "-Command", ps_script],
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
        except FileNotFoundError:
            continue
        if result.returncode == 0:
            break

    if result is None or result.returncode != 0:
        raise HTTPException(status_code=502, detail="Falha ao consultar certificados no Windows")

    raw = (result.stdout or "").strip()
    if not raw:
        return []

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=502, detail="Resposta invalida ao listar certificados") from exc

    if isinstance(parsed, dict):
        parsed = [parsed]
    if not isinstance(parsed, list):
        return []

    normalized = []
    for item in parsed:
        if not isinstance(item, dict):
            continue
        normalized.append(
            {
                "subject": str(item.get("subject", "")).strip(),
                "issuer": str(item.get("issuer", "")).strip(),
                "thumbprint": str(item.get("thumbprint", "")).strip().upper(),
                "not_after": str(item.get("not_after", "")).strip(),
                "has_private_key": bool(item.get("has_private_key", False)),
            }
        )
    return normalized


@router.get("/certificados", response_model=CertificateListResponse)
def module1_list_certificates(
    authorization: str | None = Header(default=None),
    repository: FirstAccessRepository = Depends(get_first_access_repository),
) -> CertificateListResponse:
    _require_active_user(authorization, repository)
    items_raw = _list_windows_certificates()
    items = [CertificateItem(**item) for item in items_raw]
    return CertificateListResponse(total=len(items), items=items)


@router.get("/status", response_model=Module1StatusResponse)
def module1_status(
    authorization: str | None = Header(default=None),
    repository: FirstAccessRepository = Depends(get_first_access_repository),
    module1_repository: Module1Repository = Depends(get_module1_repository),
) -> Module1StatusResponse:
    user = _require_active_user(authorization, repository)
    preferences = module1_repository.get_user_preferences(str(user["user_id"]))
    remembered_selection = None
    if preferences:
        remembered_selection = {
            "certificate_thumbprint": str(preferences.get("certificate_thumbprint") or ""),
            "procuration_cnpj": str(preferences.get("procuration_cnpj") or ""),
            "last_validation_status": str(preferences.get("last_validation_status") or ""),
        }

    return Module1StatusResponse(
        module="MODULO_1_CERTIFICADO_PROCURACOES",
        status="PRONTO_PARA_HOMOLOGACAO",
        features=[
            "listagem_certificados_windows",
            "escolha_certificado_digital",
            "selecao_procuracao_por_cnpj",
            "trilha_operacional_no_painel",
        ],
        notes=[
            "Integracao real com cert store Windows sera conectada na proxima etapa.",
            "Fluxo atual: escolher certificado e selecionar procuracao por CNPJ.",
        ],
        remembered_selection=remembered_selection,
    )


@router.post("/validar-acesso", response_model=Module1ValidateAccessResponse)
def module1_validate_access(
    payload: Module1ValidateAccessRequest,
    authorization: str | None = Header(default=None),
    repository: FirstAccessRepository = Depends(get_first_access_repository),
    module1_repository: Module1Repository = Depends(get_module1_repository),
) -> Module1ValidateAccessResponse:
    user = _require_active_user(authorization, repository)

    certs = _list_windows_certificates()
    selected_thumbprint = payload.certificate_thumbprint.strip().upper()
    procuration_cnpj = payload.procuration_cnpj.strip()
    cert_ok = any(item.get("thumbprint") == selected_thumbprint for item in certs)
    cnpj_ok = True if not procuration_cnpj else procuration_cnpj.isdigit() and len(procuration_cnpj) == 14

    checks = {
        "certificate_selected_ok": cert_ok,
        "procuration_cnpj_ok": cnpj_ok,
    }

    validation_status = "VALIDADO_FLUXO_DIRETO" if all(checks.values()) else "INVALIDO"
    module1_repository.upsert_user_preferences(
        user_id=str(user["user_id"]),
        certificate_thumbprint=selected_thumbprint,
        procuration_cnpj=procuration_cnpj,
        validation_status=validation_status,
    )

    if all(checks.values()):
        using_procuration = bool(procuration_cnpj)
        return Module1ValidateAccessResponse(
            status="VALIDADO_FLUXO_DIRETO",
            message=(
                "Fluxo validado: certificado selecionado e procuracao por CNPJ informada."
                if using_procuration
                else "Fluxo validado: certificado direto da empresa selecionado (sem procuracao por CNPJ)."
            ),
            checks=checks,
            next_steps=[
                "Conectar leitura do certificado no cert store do Windows.",
                (
                    "Executar validacao real de escopo da procuracao no CNPJ informado."
                    if using_procuration
                    else "Executar validacao real de acesso com certificado direto da empresa."
                ),
            ],
        )

    return Module1ValidateAccessResponse(
        status="INVALIDO",
        message="Falha na validacao do fluxo. Revise o certificado e, se informado, o CNPJ da procuracao.",
        checks=checks,
        next_steps=[
            "Corrigir os campos marcados como invalidos.",
            "Reexecutar validacao do fluxo de acesso direto.",
        ],
    )
