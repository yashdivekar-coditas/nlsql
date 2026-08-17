"""
Global environment configuration.

Everything the app needs from the environment is declared as a typed
field here — nowhere else in the codebase should call `os.environ`
directly. Import the single `settings` instance:

    from src.core.config import settings
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class GlobalConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ── app ──────────────────────────────────────────────────────────────
    APP_NAME: str = "nlsql"
    DEBUG: bool = False
    ENV: str = "local"

    # ── database ─────────────────────────────────────────────────────────
    DB_DRIVER: str = "postgresql+asyncpg"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "nlsql"

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"{self.DB_DRIVER}://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    # ── security ─────────────────────────────────────────────────────────
    SECRET_KEY: str = "change-me-in-.env"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    # ── cors ─────────────────────────────────────────────────────────────
    ALLOWED_ORIGINS: list[str] = ["*"]
    ALLOWED_METHODS: list[str] = ["*"]
    ALLOWED_HEADERS: list[str] = ["*"]

    # ── agent ────────────────────────────────────────────────────────────
    RETRY_CONTEXT_VERBOSITY: str = "full"  # "full" | "summarized"
    SUMMARY_SOURCE: str = "raw_answer"  # "raw_answer" | "llm_generated"
    MAX_HISTORY_TURNS: int = 10

    STATEMENT_TIMEOUT_MS: int = 15000
    ROW_CAP_LIMIT: int = 100

    from pydantic import model_validator

    @model_validator(mode="after")
    def validate_security(self) -> "GlobalConfig":
        if self.ENV != "local":
            if len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "SECRET_KEY must be at least 32 characters long in non-local environments."
                )
            if "*" in self.ALLOWED_ORIGINS:
                raise ValueError(
                    "Wildcard CORS (ALLOWED_ORIGINS=['*']) is disallowed in non-local environments."
                )
        return self


settings = GlobalConfig()
