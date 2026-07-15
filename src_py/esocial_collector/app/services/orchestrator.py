from app.integrations.db.postgres import PostgresRepository
from app.integrations.esocial.client import ESocialClient
from app.services.gestao_folha_service import GestaoFolhaService
from app.services.rubricas_service import RubricasService
from app.services.totalizadores_service import TotalizadoresService


class OrchestratorService:
    def __init__(self, client: ESocialClient, repository: PostgresRepository) -> None:
        self.rubricas_service = RubricasService(client, repository)
        self.totalizadores_service = TotalizadoresService(client, repository)
        self.gestao_folha_service = GestaoFolhaService(client, repository)

    def run_full_sync(self) -> None:
        self.rubricas_service.run()
        self.totalizadores_service.run()
        self.gestao_folha_service.run()
