from app.integrations.db.postgres import PostgresRepository
from app.integrations.esocial.client import ESocialClient


class TotalizadoresService:
    def __init__(self, client: ESocialClient, repository: PostgresRepository) -> None:
        self.client = client
        self.repository = repository

    def run(self) -> None:
        data = self.client.fetch_totalizadores()
        self.repository.upsert_totalizadores(data)
