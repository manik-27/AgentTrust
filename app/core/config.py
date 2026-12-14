from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "AgentTrust"
    APP_VERSION: str = "1.0.0"
    DATABASE_URL: str = "sqlite:///./agenttrust.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    SECRET_KEY: str
    ADMIN_API_KEY: str

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
