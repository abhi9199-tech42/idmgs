from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    PROJECT_NAME: str = "IDMGS"
    VERSION: str = "0.1.0"
    MANAGEMENT_DATABASE_URL: str = (
        "postgresql+psycopg://idmgs:idmgs_password@localhost:5432/idmgs_management"
    )
    DEFAULT_STATEMENT_TIMEOUT_MS: int = 5000

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
