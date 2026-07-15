from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    esocial_env: str = "producao"
    cert_type: str = "A1"
    cert_path: str = ""
    cert_password: str = ""
    log_level: str = "INFO"
    raw_storage_root: str = "../../storage/raw"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
