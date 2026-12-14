# language: Python 3.12, file: tests/unit/test_model_gateway.py
import pytest

from banking_ai.core.enums import DataClassification, ProviderName
from banking_ai.core.exceptions import PolicyViolationError, ProviderUnavailableError
from banking_ai.model_gateway.providers.base import BaseProviderAdapter, LLMRequest, LLMResponse
from banking_ai.model_gateway.router import ModelGatewayRouter


class FailingAdapter(BaseProviderAdapter):
    def __init__(self, provider_name: ProviderName) -> None:
        self.provider_name = provider_name

    def generate(self, request: LLMRequest, model: str) -> LLMResponse:
        raise RuntimeError("Simulated provider outage")


def test_restricted_data_blocks_ineligible_provider() -> None:
    router = ModelGatewayRouter()
    with pytest.raises(PolicyViolationError):
        router.route(
            LLMRequest(prompt="Confidential account summary"),
            classification=DataClassification.RESTRICTED,
            preferred_provider=ProviderName.ANTHROPIC,
        )


def test_restricted_data_never_falls_back_to_ineligible_provider() -> None:
    router = ModelGatewayRouter()
    router.register_adapter(ProviderName.AZURE_OPENAI, FailingAdapter(ProviderName.AZURE_OPENAI))
    router.register_adapter(ProviderName.OLLAMA, FailingAdapter(ProviderName.OLLAMA))

    with pytest.raises(ProviderUnavailableError):
        router.route(
            LLMRequest(prompt="Restricted data query"),
            classification=DataClassification.RESTRICTED,
            use_cache=False,
        )


def test_eligible_routing_and_caching() -> None:
    router = ModelGatewayRouter()
    req = LLMRequest(prompt="Explain KYC verification steps")
    resp1 = router.route(req, classification=DataClassification.INTERNAL, preferred_provider=ProviderName.AZURE_OPENAI)
    resp2 = router.route(req, classification=DataClassification.INTERNAL, preferred_provider=ProviderName.AZURE_OPENAI)
    assert resp1.provider == ProviderName.AZURE_OPENAI
    assert resp1.content == resp2.content
