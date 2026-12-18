from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "test", "staging", "production"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Python Backend Skeleton"
    environment: Environment = "development"
    database_url: str = "sqlite:///./app.db"
    allow_sqlite_in_production: bool = False
    secret_key: SecretStr = SecretStr("change-me-in-development")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=30, ge=1, le=1440)
    cors_origins: list[str] = ["http://localhost:3000"]
    log_level: str = "INFO"

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        # Use psycopg 3 explicitly for PostgreSQL, regardless of common URL spelling.
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    def validate_runtime_security(self) -> None:
        if self.environment == "production":
            if self.secret_key.get_secret_value() == "change-me-in-development":
                raise ValueError("SECRET_KEY must be explicitly configured in production")
            if len(self.secret_key.get_secret_value()) < 32:
                raise ValueError("SECRET_KEY must contain at least 32 characters in production")
            if self.database_url.startswith("sqlite") and not self.allow_sqlite_in_production:
                raise ValueError(
                    "PostgreSQL is the recommended production database. "
                    "Set ALLOW_SQLITE_IN_PRODUCTION=true only for an intentional "
                    "single-node/lightweight deployment."
                )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_runtime_security()
    return settings
