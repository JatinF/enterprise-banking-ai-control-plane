# language: Python 3.12, file: src/banking_ai/model_gateway/router.py
import hashlib
from dataclasses import dataclass

from banking_ai.core.enums import DataClassification, ProviderName
from banking_ai.core.exceptions import PolicyViolationError, ProviderUnavailableError
from banking_ai.model_gateway.cost_tracker import cost_tracker
from banking_ai.model_gateway.policies import (
    DEFAULT_PROVIDER_POLICIES,
    eligible_providers_for,
    is_provider_eligible,
)
from banking_ai.model_gateway.providers.anthropic_provider import AnthropicAdapter
from banking_ai.model_gateway.providers.azure_openai import AzureOpenAIAdapter
from banking_ai.model_gateway.providers.base import BaseProviderAdapter, LLMRequest, LLMResponse
from banking_ai.model_gateway.providers.bedrock_provider import BedrockAdapter
from banking_ai.model_gateway.providers.gemini_provider import GeminiAdapter
from banking_ai.model_gateway.providers.mistral_provider import MistralAdapter
from banking_ai.model_gateway.providers.ollama_provider import OllamaAdapter
from banking_ai.model_gateway.providers.openai_provider import OpenAIAdapter
from banking_ai.observability.telemetry import LLM_TOKENS_TOTAL


@dataclass
class CircuitState:
    failures: int = 0
    open: bool = False


class ModelGatewayRouter:
    """Policy-driven multi-LLM router with circuit breakers, caching, and policy-safe fallbacks."""

    def __init__(self, failure_threshold: int = 3) -> None:
        self._adapters: dict[ProviderName, BaseProviderAdapter] = {
            ProviderName.AZURE_OPENAI: AzureOpenAIAdapter(),
            ProviderName.OPENAI: OpenAIAdapter(),
            ProviderName.ANTHROPIC: AnthropicAdapter(),
            ProviderName.GEMINI: GeminiAdapter(),
            ProviderName.BEDROCK: BedrockAdapter(),
            ProviderName.OLLAMA: OllamaAdapter(),
            ProviderName.MISTRAL: MistralAdapter(),
        }
        self._circuits: dict[ProviderName, CircuitState] = {
            p: CircuitState() for p in self._adapters
        }
        self._failure_threshold = failure_threshold
        self._cache: dict[str, LLMResponse] = {}

    def register_adapter(self, provider: ProviderName, adapter: BaseProviderAdapter) -> None:
        self._adapters[provider] = adapter

    def _cache_key(
        self,
        request: LLMRequest,
        classification: DataClassification,
        provider: ProviderName,
        model: str,
    ) -> str:
        raw = f"{classification.value}|{provider.value}|{model}|{request.system_prompt}|{request.prompt}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def route(
        self,
        request: LLMRequest,
        *,
        classification: DataClassification = DataClassification.INTERNAL,
        tenant_id: str = "tenant-retail-bank",
        preferred_provider: ProviderName | None = None,
        use_cache: bool = True,
    ) -> LLMResponse:
        eligible = eligible_providers_for(classification)
        if not eligible:
            raise ProviderUnavailableError(f"No providers eligible for {classification.value}")

        if preferred_provider is not None:
            if not is_provider_eligible(preferred_provider, classification):
                raise PolicyViolationError(
                    f"Provider '{preferred_provider.value}' is prohibited for '{classification.value}' data"
                )
            ordered = [preferred_provider] + [p for p in eligible if p != preferred_provider]
        else:
            # Latency-aware ordering among eligible providers, preferring Azure OpenAI / Ollama for sensitive data
            ordered = sorted(
                eligible,
                key=lambda p: (
                    0 if p == ProviderName.AZURE_OPENAI else 1,
                    DEFAULT_PROVIDER_POLICIES[p].baseline_latency_ms,
                ),
            )

        last_error: Exception | None = None
        for provider in ordered:
            # Policy invariant: never fall back to an ineligible provider
            if not is_provider_eligible(provider, classification):
                continue

            circuit = self._circuits[provider]
            if circuit.open:
                continue

            policy = DEFAULT_PROVIDER_POLICIES[provider]
            model = request.model if (request.model in policy.allowed_models) else policy.pinned_default_model

            key = self._cache_key(request, classification, provider, model)
            if use_cache and key in self._cache:
                return self._cache[key]

            try:
                response = self._adapters[provider].generate(request, model)
                circuit.failures = 0
                cost_tracker.record(
                    provider=provider,
                    model=model,
                    input_tokens=response.input_tokens,
                    output_tokens=response.output_tokens,
                    tenant_id=tenant_id,
                )
                LLM_TOKENS_TOTAL.labels(provider=provider.value, model=model, direction="input").inc(
                    response.input_tokens
                )
                LLM_TOKENS_TOTAL.labels(provider=provider.value, model=model, direction="output").inc(
                    response.output_tokens
                )
                if use_cache:
                    self._cache[key] = response
                return response
            except Exception as exc:  # noqa: BLE001
                circuit.failures += 1
                if circuit.failures >= self._failure_threshold:
                    circuit.open = True
                last_error = exc

        raise ProviderUnavailableError(
            f"All eligible providers failed for '{classification.value}': {last_error}"
        )


model_gateway = ModelGatewayRouter()
