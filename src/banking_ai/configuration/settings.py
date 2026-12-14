# language: Python 3.12, file: src/banking_ai/configuration/settings.py
from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Enterprise Banking AI Control Plane"
    app_version: str = "0.2.0"
    app_env: str = Field(default="local")
    deployment_profile: str = Field(default="local")  # local | simulated | azure_hybrid | azure_enterprise
    log_level: str = Field(default="INFO")

    # Security & Authentication
    enable_dev_auth: bool = Field(default=True)
    jwt_secret_key: str = Field(default="dev-local-jwt-secret-change-in-prod")
    jwt_algorithm: str = Field(default="HS256")
    default_tenant_id: str = Field(default="tenant-retail-bank")

    # Microsoft Entra ID (OIDC / JWKS)
    entra_tenant_id: str = Field(default="")
    entra_audience: str = Field(default="")
    entra_issuer: str = Field(default="")
    entra_jwks_url: str = Field(default="")

    # API Hardening
    cors_allowed_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )
    rate_limit_requests_per_minute: int = 120
    max_request_body_bytes: int = 1_048_576
    request_timeout_seconds: float = 30.0

    # Persistence & Cache
    database_url: str = Field(default="sqlite:///./banking_ai_local.db")
    redis_url: str = Field(default="redis://localhost:6379/0")

    # Azure & External Provider Configuration
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_api_version: str = "2024-08-01-preview"
    azure_openai_deployment: str = "gpt-4o"

    openai_api_key: str = ""
    anthropic_api_key: str = ""
    gemini_api_key: str = ""
    mistral_api_key: str = ""
    aws_region: str = "us-east-1"
    ollama_base_url: str = "http://localhost:11434"

    azure_search_endpoint: str = ""
    azure_search_api_key: str = ""
    azure_search_index: str = "banking-policies-v1"

    azure_doc_intel_endpoint: str = ""
    azure_doc_intel_key: str = ""
    azure_key_vault_url: str = ""
    adls_account_name: str = ""
    adls_filesystem: str = "banking-lakehouse"
    databricks_host: str = ""
    databricks_token: str = ""
    azure_ml_workspace: str = ""

    @model_validator(mode="after")
    def validate_nonlocal_security(self) -> "Settings":
        if self.app_env != "local":
            if self.enable_dev_auth:
                raise ValueError("enable_dev_auth must be False outside local environments")
            if self.jwt_secret_key == "dev-local-jwt-secret-change-in-prod" and not self.entra_jwks_url:
                raise ValueError(
                    "Non-local environments must configure Microsoft Entra ID JWKS or a non-default JWT secret"
                )
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
