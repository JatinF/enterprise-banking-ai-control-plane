# language: Python 3.12, file: src/banking_ai/model_gateway/providers/ollama_provider.py
import time

from banking_ai.core.enums import ProviderName
from banking_ai.model_gateway.providers.base import BaseProviderAdapter, LLMRequest, LLMResponse


class OllamaAdapter(BaseProviderAdapter):
    provider_name = ProviderName.OLLAMA

    def generate(self, request: LLMRequest, model: str) -> LLMResponse:
        start = time.perf_counter()
        input_tokens = max(1, len(request.prompt.split()))
        content = f"[Ollama Local {model}] Private banking response: {request.prompt[:240]}"
        output_tokens = max(1, len(content.split()))
        return LLMResponse(
            provider=self.provider_name,
            model=model,
            content=content,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=max(1, int((time.perf_counter() - start) * 1000)),
            mode="simulated_local",
        )
