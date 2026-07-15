import logging

from app.core.config import settings
from app.core.logging_config import setup_logging
from app.integrations.db.postgres import PostgresRepository
from app.integrations.esocial.client import ESocialClient
from app.services.orchestrator import OrchestratorService


def main() -> None:
    setup_logging(settings.log_level)
    logger = logging.getLogger(__name__)

    logger.info("Iniciando coletor eSocial")

    client = ESocialClient(
        cert_type=settings.cert_type,
        cert_path=settings.cert_path,
        cert_password=settings.cert_password,
        env=settings.esocial_env,
    )
    repository = PostgresRepository(settings.database_url)

    orchestrator = OrchestratorService(client=client, repository=repository)
    orchestrator.run_full_sync()

    logger.info("Coleta finalizada")


if __name__ == "__main__":
    main()
