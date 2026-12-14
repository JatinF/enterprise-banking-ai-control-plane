# language: Python 3.12, file: src/banking_ai/configuration/settings.py
from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Azure Enterprise Banking AI Platform"
    app_version: str = "0.1.0"
    app_env: str = Field(default="local")
    deployment_profile: str = Field(default="local")
    log_level: str = Field(default="INFO")

    jwt_secret_key: str = Field(default="dev-local-jwt-secret-change-in-prod")
    jwt_algorithm: str = Field(default="HS256")
    default_tenant_id: str = Field(default="tenant-retail-bank")

    database_url: str = Field(default="sqlite:///./banking_ai_local.db")
    redis_url: str = Field(default="redis://localhost:6379/0")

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

    rate_limit_requests_per_minute: int = 120
    request_timeout_seconds: float = 30.0


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
