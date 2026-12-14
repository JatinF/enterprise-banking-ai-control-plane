# language: Python 3.12, file: src/banking_ai/model_gateway/providers/base.py
from abc import ABC, abstractmethod

from pydantic import BaseModel, Field

from banking_ai.core.enums import ProviderName


class LLMRequest(BaseModel):
    prompt: str
    system_prompt: str = "You are a governed enterprise banking AI assistant."
    model: str | None = None
    temperature: float = 0.1
    max_tokens: int = 512
    structured_schema: dict | None = None


class LLMResponse(BaseModel):
    provider: ProviderName
    model: str
    content: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    mode: str = "simulated_local"
    metadata: dict = Field(default_factory=dict)


class BaseProviderAdapter(ABC):
    provider_name: ProviderName

    @abstractmethod
    def generate(self, request: LLMRequest, model: str) -> LLMResponse:
        """Execute inference against the provider or deterministic local simulation."""
