# language: Python 3.12, file: src/banking_ai/model_gateway/providers/azure_openai.py
import time

from banking_ai.core.enums import ProviderName
from banking_ai.model_gateway.providers.base import BaseProviderAdapter, LLMRequest, LLMResponse


class AzureOpenAIAdapter(BaseProviderAdapter):
    provider_name = ProviderName.AZURE_OPENAI

    def generate(self, request: LLMRequest, model: str) -> LLMResponse:
        start = time.perf_counter()
        input_tokens = max(1, len(request.prompt.split()) + len(request.system_prompt.split()))
        content = f"[Azure OpenAI {model}] Grounded banking response: {request.prompt[:240]}"
        output_tokens = max(1, len(content.split()))
        latency_ms = max(1, int((time.perf_counter() - start) * 1000))
        return LLMResponse(
            provider=self.provider_name,
            model=model,
            content=content,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            mode="simulated_local",
        )
