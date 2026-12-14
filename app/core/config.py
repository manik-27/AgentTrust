from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "AgentTrust"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: Literal["development", "testing", "production"] = "development"
    DATABASE_URL: str = "sqlite:///./agenttrust.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    SECRET_KEY: str
    ADMIN_API_KEY: str

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.ENVIRONMENT == "production":
            if self.DATABASE_URL.startswith("sqlite"):
                raise ValueError(
                    "Production requires a non-SQLite database."
                )

            if len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "Production SECRET_KEY must contain at least 32 characters."
                )

            if len(self.ADMIN_API_KEY) < 32:
                raise ValueError(
                    "Production ADMIN_API_KEY must contain at least 32 characters."
                )

        return self


settings = Settings()
