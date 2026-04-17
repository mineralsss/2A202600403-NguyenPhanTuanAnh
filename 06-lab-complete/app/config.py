from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Production AI Agent"
    app_version: str = "1.0.0"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"

    redis_url: str = "redis://redis:6379/0"
    agent_api_key: str = Field(default="secret", alias="AGENT_API_KEY")
    rate_limit_per_minute: int = 10
    monthly_budget_usd: float = 10.0
    conversation_ttl_seconds: int = 604800
    max_history_messages: int = 20

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
