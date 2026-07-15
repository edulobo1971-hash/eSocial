from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    email_provider: str = "stub"
    email_from_default: str = "mcap@mcap.com.br"
    approval_inbox_email: str = "mcap@mcap.com.br"
    smtp_host: str = "localhost"
    smtp_port: int = 25
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_tls: bool = False
    smtp_ssl: bool = False
    jwt_secret: str = "dev-change-me"
    jwt_algorithm: str = "HS256"
    access_token_exp_minutes: int = 120
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
