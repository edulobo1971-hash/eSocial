import re
from datetime import datetime

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.db import get_engine
from app.modules.auth.repository import FirstAccessRepository
from app.modules.auth.security import decode_access_token
from app.modules.extracao.repository import Module2ExecutionRepository

router = APIRouter(prefix="/api/modulo2", tags=["modulo2"])

DEFAULT_TABELAS_RUBRICAS = ["1", "2", "4", "10", "19", "22", "EA001"]


class Module2ExtractRequest(BaseModel):
    extraction_type: str = Field(default="dados_base", min_length=3, max_length=50)
    reference_period: str = Field(default="", max_length=7)
    scope: str = Field(default="tenant_atual", min_length=3, max_length=30)
    tabela_rubrica: str = Field(default="1", max_length=10)
    partition_size: int = Field(default=500, ge=1, le=2000)
    partition_number: int = Field(default=1, ge=1, le=500000)


class Module2ExtractResponse(BaseModel):
    status: str
    message: str
    storage_mode: str
    staging_id: int
    extraction_type: str
    reference_period: str
    scope: str
    tabela_rubrica: str
    items: list[dict]
    extracted_data: list[dict]
    extracted_count: int
    total_available: int
    total_partitions: int
    partition_size: int
    partition_number: int
    next_steps: list[str]
    history: list[dict]
    model_config = ConfigDict(extra="forbid")


class Module2RubricasSyncRequest(BaseModel):
    reference_period: str = Field(default="", max_length=7)
    tabela_rubrica: str = Field(default="1", max_length=10)
    simulated_volume: int = Field(default=250, ge=1, le=5000)


class Module2RubricasSyncResponse(BaseModel):
    status: str
    message: str
    source_mode: str
    tenant_id: str
    cnpj_fk: str
    tabela_rubrica: str
    total_before: int
    inserted: int
    updated: int
    total_after: int
    model_config = ConfigDict(extra="forbid")


def get_first_access_repository() -> FirstAccessRepository:
    return FirstAccessRepository(get_engine())


def get_module2_repository() -> Module2ExecutionRepository:
    return Module2ExecutionRepository(get_engine())


def _extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="Token ausente")
    prefix = "Bearer "
    if not authorization.startswith(prefix):
        raise HTTPException(status_code=401, detail="Formato de token invalido")
    return authorization[len(prefix) :]


def _build_items(extraction_type: str, reference_period: str, scope: str, extracted_data: list[dict]) -> list[dict]:
    base_context = {
        "reference_period": reference_period or "sem_periodo",
        "scope": scope,
    }
    has_data = len(extracted_data) > 0

    if extraction_type == "rubricas":
        return [
            {
                **base_context,
                "code": "R001",
                "name": "Rubrica principal",
                "status": "PRONTA" if has_data else "SEM_DADOS",
                "competence_rule": f">= {reference_period}",
            },
            {
                **base_context,
                "code": "R002",
                "name": "Base de desconto",
                "status": "PRONTA" if has_data else "SEM_DADOS",
                "competence_rule": f">= {reference_period}",
            },
        ]
    if extraction_type == "totalizadores":
        return [
            {**base_context, "code": "T001", "name": "Totalizador bruto", "status": "PRONTO" if has_data else "SEM_DADOS"},
            {**base_context, "code": "T002", "name": "Totalizador liquido", "status": "PRONTO" if has_data else "SEM_DADOS"},
        ]
    if extraction_type == "gestao_folha":
        return [
            {**base_context, "code": "GF001", "name": "Indicador de gestao", "status": "EM_TRIAGEM" if has_data else "SEM_DADOS"},
            {**base_context, "code": "GF002", "name": "Base consolidada", "status": "EM_TRIAGEM" if has_data else "SEM_DADOS"},
        ]

    return [
        {**base_context, "code": "D001", "name": "Identificacao do tenant", "status": "PRONTO" if has_data else "SEM_DADOS"},
        {**base_context, "code": "D002", "name": "Recorte inicial de dados", "status": "PRONTO" if has_data else "SEM_DADOS"},
        {**base_context, "code": "D003", "name": "Fila de persistencia", "status": "PRONTO" if has_data else "SEM_DADOS"},
    ]


def _build_extracted_data(extraction_type: str, reference_period: str, scope: str) -> list[dict]:
    # Placeholder mantido por compatibilidade, sem uso direto no fluxo atual.
    return []


def _validate_reference_period(extraction_type: str, reference_period: str) -> None:
    if not re.fullmatch(r"\d{4}-\d{2}", reference_period):
        raise HTTPException(
            status_code=422,
            detail="O período de referência deve ser informado no formato AAAA-MM",
        )


def _normalize_tabela_rubrica(value: str) -> str:
    normalized = re.sub(r"[^0-9A-Za-z]", "", str(value or "")).upper()
    if normalized in {"", "TODOS", "TODAS", "ALL"}:
        return "TODAS"
    if normalized.isdigit():
        return str(int(normalized))
    return normalized[:10] or "1"


def _is_all_tabelas(tabela_rubrica: str) -> bool:
    return _normalize_tabela_rubrica(tabela_rubrica) == "TODAS"


def _resolve_tabelas_for_sync(tabela_rubrica: str) -> list[str]:
    normalized = _normalize_tabela_rubrica(tabela_rubrica)
    if normalized == "TODAS":
        return DEFAULT_TABELAS_RUBRICAS
    return [normalized]


def _build_stub_rubricas_payload(reference_period: str, tabela_rubrica: str, simulated_volume: int) -> list[dict]:
    base_year = int(reference_period.split("-")[0]) if reference_period and "-" in reference_period else 2018
    base_month = int(reference_period.split("-")[1]) if reference_period and "-" in reference_period else 1
    tabela_rubrica = _normalize_tabela_rubrica(tabela_rubrica)
    data_recepcao = datetime.now()
    catalog = [
        {"codigo": "1000", "descricao": "Salario base", "natureza": "1000", "tipo": "PROVENTO", "cp": "11", "ir": "11", "fgts": "11"},
        {"codigo": "1002", "descricao": "Adicional noturno", "natureza": "1002", "tipo": "PROVENTO", "cp": "11", "ir": "11", "fgts": "11"},
        {"codigo": "1003", "descricao": "Hora extra 50%", "natureza": "1003", "tipo": "PROVENTO", "cp": "11", "ir": "11", "fgts": "11"},
        {"codigo": "1004", "descricao": "Hora extra 100%", "natureza": "1004", "tipo": "PROVENTO", "cp": "11", "ir": "11", "fgts": "11"},
        {"codigo": "1200", "descricao": "DSR sobre horas extras", "natureza": "1200", "tipo": "PROVENTO", "cp": "11", "ir": "11", "fgts": "11"},
        {"codigo": "1300", "descricao": "Decimo terceiro salario", "natureza": "1300", "tipo": "PROVENTO", "cp": "12", "ir": "12", "fgts": "12"},
        {"codigo": "1400", "descricao": "Ferias gozadas", "natureza": "1400", "tipo": "PROVENTO", "cp": "11", "ir": "11", "fgts": "11"},
        {"codigo": "1401", "descricao": "Abono pecuniario ferias", "natureza": "1401", "tipo": "PROVENTO", "cp": "00", "ir": "11", "fgts": "00"},
        {"codigo": "1600", "descricao": "Comissao sobre vendas", "natureza": "1600", "tipo": "PROVENTO", "cp": "11", "ir": "11", "fgts": "11"},
        {"codigo": "1700", "descricao": "Premio produtividade", "natureza": "1700", "tipo": "PROVENTO", "cp": "21", "ir": "11", "fgts": "21"},
        {"codigo": "1800", "descricao": "Ajuda de custo", "natureza": "1800", "tipo": "PROVENTO", "cp": "00", "ir": "14", "fgts": "00"},
        {"codigo": "9201", "descricao": "Desconto vale transporte", "natureza": "9201", "tipo": "DESCONTO", "cp": "00", "ir": "00", "fgts": "00"},
        {"codigo": "9202", "descricao": "Desconto vale refeicao", "natureza": "9202", "tipo": "DESCONTO", "cp": "00", "ir": "00", "fgts": "00"},
        {"codigo": "9210", "descricao": "Desconto faltas", "natureza": "9210", "tipo": "DESCONTO", "cp": "11", "ir": "11", "fgts": "11"},
        {"codigo": "9220", "descricao": "Contribuicao sindical", "natureza": "9220", "tipo": "DESCONTO", "cp": "00", "ir": "00", "fgts": "00"},
        {"codigo": "9230", "descricao": "Pensao alimenticia", "natureza": "9230", "tipo": "DESCONTO", "cp": "00", "ir": "31", "fgts": "00"},
    ]

    rows: list[dict] = []
    for i in range(simulated_volume):
        item = catalog[i % len(catalog)]
        month = ((base_month - 1 + i) % 12) + 1
        year = base_year + ((base_month - 1 + i) // 12)
        ini = f"{year:04d}-{month:02d}"
        rows.append(
            {
                "codigo": item["codigo"],
                "tabela_rubrica": tabela_rubrica,
                "inicio_validade": ini,
                "termino_validade": None,
                "descricao_rubrica": item["descricao"],
                "natureza_rubrica": item["natureza"],
                "tipo_rubrica": item["tipo"],
                "incidencia_cp": item["cp"],
                "incidencia_ir": item["ir"],
                "incidencia_fgts": item["fgts"],
                "data_recepcao": data_recepcao,
                "acao": "ATIVA",
            }
        )
    return rows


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


@router.post("/extrair", response_model=Module2ExtractResponse)
def module2_extract_data(
    payload: Module2ExtractRequest,
    authorization: str | None = Header(default=None),
    repository: FirstAccessRepository = Depends(get_first_access_repository),
    module2_repository: Module2ExecutionRepository = Depends(get_module2_repository),
) -> Module2ExtractResponse:
    user = _require_active_user(authorization, repository)

    extraction_type = payload.extraction_type.strip() or "dados_base"
    reference_period = payload.reference_period.strip()
    scope = payload.scope.strip() or "tenant_atual"
    tabela_rubrica = _normalize_tabela_rubrica(payload.tabela_rubrica)
    tabela_filter = "" if _is_all_tabelas(tabela_rubrica) else tabela_rubrica
    partition_size = payload.partition_size
    partition_number = payload.partition_number
    partition_offset = (partition_number - 1) * partition_size
    _validate_reference_period(extraction_type, reference_period)

    if extraction_type == "rubricas":
        tenant_cnpj = module2_repository.fetch_tenant_cnpj(str(user["tenant_id"]))
        total_available = module2_repository.count_rubricas(
            tenant_id=str(user["tenant_id"]),
            cnpj_fk=tenant_cnpj,
            tabela_rubrica=tabela_filter,
            reference_period=reference_period,
        )
        extracted_data = module2_repository.fetch_rubricas(
            tenant_id=str(user["tenant_id"]),
            cnpj_fk=tenant_cnpj,
            tabela_rubrica=tabela_filter,
            reference_period=reference_period,
            limit=partition_size,
            offset=partition_offset,
        )
        for entry in extracted_data:
            entry["competencia_referencia"] = reference_period
            entry["regra_competencia"] = f">= {reference_period}"
            entry["scope"] = scope
            if not entry.get("tabela_rubrica"):
                entry["tabela_rubrica"] = tabela_rubrica
    elif extraction_type == "totalizadores":
        total_available = module2_repository.count_totalizadores(reference_period=reference_period)
        extracted_data = module2_repository.fetch_totalizadores(
            reference_period=reference_period,
            limit=partition_size,
            offset=partition_offset,
        )
    elif extraction_type == "gestao_folha":
        total_available = module2_repository.count_gestao_folha(reference_period=reference_period)
        extracted_data = module2_repository.fetch_gestao_folha(
            reference_period=reference_period,
            limit=partition_size,
            offset=partition_offset,
        )
    else:
        total_available = 0
        extracted_data = []

    total_partitions = max(1, (total_available + partition_size - 1) // partition_size)

    items = _build_items(extraction_type, reference_period, scope, extracted_data)
    staging_payload = {
        "extraction_type": extraction_type,
        "reference_period": reference_period,
        "scope": scope,
        "items": items,
        "extracted_data": extracted_data,
    }
    staging_id = module2_repository.insert_staging_payload(
        tenant_id=str(user["tenant_id"]),
        user_id=str(user["user_id"]),
        extraction_type=extraction_type,
        reference_period=reference_period,
        scope=scope,
        source="module2_api",
        payload=staging_payload,
    )

    next_steps = [
        "Conectar a rotina de leitura real ao backend.",
        "Persistir o retorno por período de apuração.",
        "Abrir a trilha para rubricas, totalizadores e demais dados de gestão.",
    ]
    next_steps.insert(
        0,
        f"Partição atual: {partition_number}/{total_partitions} | tamanho do lote: {partition_size} | total disponível: {total_available}.",
    )
    if extraction_type == "rubricas":
        next_steps.insert(0, f"Aplicar filtro de competência >= {reference_period} para Rubricas.")

    execution_message = "Extracao encaminhada pelo backend para a primeira etapa operacional com itens estruturados."
    response_message = "Extracao executada em modo real de staging e registrada no PostgreSQL."
    if extraction_type == "rubricas":
        execution_message = (
            f"Extracao de Rubricas preparada com filtro de competência >= {reference_period}."
        )
        response_message = (
            f"Extracao de Rubricas executada em staging com filtro de competência >= {reference_period}."
        )

    if not extracted_data and total_available > 0:
        execution_message = (
            f"Partição {partition_number} sem dados para {extraction_type}; total disponível no filtro: {total_available}."
        )
        response_message = (
            f"Partição {partition_number} sem dados. Total disponível para o filtro: {total_available}."
        )
    elif not extracted_data:
        execution_message = (
            f"Extracao preparada, mas sem dados encontrados na base para {extraction_type} no filtro aplicado."
        )
        response_message = (
            f"Sem dados encontrados na base eSocial para {extraction_type} com o filtro informado."
        )

    module2_repository.insert_execution(
        tenant_id=str(user["tenant_id"]),
        user_id=str(user["user_id"]),
        extraction_type=extraction_type,
        reference_period=reference_period,
        scope=scope,
        status="EXTRACAO_PREPARADA",
        message=execution_message,
        items=items,
        next_steps=next_steps,
    )

    history = module2_repository.list_recent_executions(str(user["tenant_id"]), limit=5)

    return Module2ExtractResponse(
        status="EXTRACAO_PREPARADA",
        message=response_message,
        storage_mode="STAGING",
        staging_id=staging_id,
        extraction_type=extraction_type,
        reference_period=reference_period,
        scope=scope,
        tabela_rubrica=tabela_rubrica,
        items=items,
        extracted_data=extracted_data,
        extracted_count=len(extracted_data),
        total_available=total_available,
        total_partitions=total_partitions,
        partition_size=partition_size,
        partition_number=partition_number,
        next_steps=next_steps,
        history=history,
    )


@router.post("/sincronizar-rubricas", response_model=Module2RubricasSyncResponse)
def module2_sync_rubricas(
    payload: Module2RubricasSyncRequest,
    authorization: str | None = Header(default=None),
    repository: FirstAccessRepository = Depends(get_first_access_repository),
    module2_repository: Module2ExecutionRepository = Depends(get_module2_repository),
) -> Module2RubricasSyncResponse:
    user = _require_active_user(authorization, repository)
    reference_period = payload.reference_period.strip() or "2018-01"
    tabela_rubrica = _normalize_tabela_rubrica(payload.tabela_rubrica)
    tabelas_alvo = _resolve_tabelas_for_sync(tabela_rubrica)
    _validate_reference_period("rubricas", reference_period)

    tenant_id = str(user["tenant_id"])
    cnpj_fk = module2_repository.fetch_tenant_cnpj(tenant_id)

    total_before = 0
    cleaned = 0
    inserted_total = 0
    updated_total = 0
    total_after = 0

    for tabela in tabelas_alvo:
        total_before += module2_repository.count_rubricas(
            tenant_id=tenant_id,
            cnpj_fk=cnpj_fk,
            tabela_rubrica=tabela,
            reference_period=reference_period,
        )

        cleaned += module2_repository.purge_stub_rubricas_for_tenant(
            tenant_id=tenant_id,
            cnpj_fk=cnpj_fk,
            tabela_rubrica=tabela,
        )

        # Fonte temporaria de homologacao: gera volume controlado por tenant/cnpj.
        stub_rows = _build_stub_rubricas_payload(reference_period, tabela, payload.simulated_volume)
        upsert_result = module2_repository.upsert_rubricas_for_tenant(
            tenant_id=tenant_id,
            cnpj_fk=cnpj_fk,
            tabela_rubrica=tabela,
            rows=stub_rows,
        )
        inserted_total += int(upsert_result.get("inserted", 0))
        updated_total += int(upsert_result.get("updated", 0))

        total_after += module2_repository.count_rubricas(
            tenant_id=tenant_id,
            cnpj_fk=cnpj_fk,
            tabela_rubrica=tabela,
            reference_period=reference_period,
        )

    return Module2RubricasSyncResponse(
        status="SINCRONIZADO",
        message=(
            "Sincronizacao concluida no modo de homologacao. "
            f"O volume local foi atualizado para suportar extracao paginada (limpos {cleaned} registros de stub antigo)."
        ),
        source_mode="LOCAL_STUB_HOMOLOGACAO",
        tenant_id=tenant_id,
        cnpj_fk=cnpj_fk,
        tabela_rubrica=tabela_rubrica,
        total_before=total_before,
        inserted=inserted_total,
        updated=updated_total,
        total_after=total_after,
    )