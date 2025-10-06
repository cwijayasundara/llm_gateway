"""Application configuration and settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, PostgresDsn, RedisDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "LLM Gateway"
    app_env: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    log_level: str = "INFO"

    # API
    api_v1_prefix: str = "/v1"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Database
    database_url: PostgresDsn = Field(
        default="postgresql+asyncpg://llmgateway:password@localhost:5432/llmgateway"
    )
    database_pool_size: int = 20
    database_max_overflow: int = 10

    # Redis
    redis_url: RedisDsn = Field(default="redis://localhost:6379/0")
    redis_max_connections: int = 50

    # Rate Limiting
    rate_limit_enabled: bool = True
    default_rate_limit_rpm: int = 60  # requests per minute
    default_rate_limit_tpm: int = 100000  # tokens per minute

    # OpenTelemetry
    otel_enabled: bool = True
    otel_service_name: str = "llm-gateway"
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"

    # Security
    secret_key: str = Field(default="change-this-secret-key-in-production")
    api_key_prefix: str = "llmgw_"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # LLM Providers (optional)
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    google_api_key: str | None = None
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
    aws_region_name: str = "us-east-1"

    # Features
    enable_caching: bool = True
    cache_ttl_seconds: int = 3600
    enable_usage_tracking: bool = True
    enable_cost_tracking: bool = True

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
