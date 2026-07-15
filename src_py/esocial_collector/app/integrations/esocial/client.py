import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from app.utils.file_store import ensure_domain_folder, write_json


class ESocialClient:
    """Cliente de integracao com eSocial.

    Esta classe e um stub inicial. A implementacao real deve encapsular:
    - autenticacao via certificado digital
    - selecao de procuracao eletronica
    - chamada dos endpoints/fluxos de download
    """

    def __init__(self, cert_type: str, cert_path: str, cert_password: str, env: str) -> None:
        self.cert_type = cert_type
        self.cert_path = cert_path
        self.cert_password = cert_password
        self.env = env
        self.logger = logging.getLogger(self.__class__.__name__)

    def fetch_rubricas(self) -> list[dict[str, Any]]:
        data = [{"codigo": "R001", "descricao": "Salario Base", "natureza": "1000"}]
        self._save_raw("rubricas", data)
        return data

    def fetch_totalizadores(self) -> list[dict[str, Any]]:
        data = [{"periodo": "2026-06", "total_bruto": 150000.0, "total_liquido": 120000.0}]
        self._save_raw("totalizadores", data)
        return data

    def fetch_gestao_folha(self) -> list[dict[str, Any]]:
        data = [{"competencia": "2026-06", "qtd_colaboradores": 32, "status": "fechada"}]
        self._save_raw("gestao_folha", data)
        return data

    def _save_raw(self, domain: str, payload: list[dict[str, Any]]) -> None:
        folder = ensure_domain_folder(domain)
        filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        target = Path(folder) / filename
        write_json(target, payload)
        self.logger.info("Raw salvo em %s", target)
