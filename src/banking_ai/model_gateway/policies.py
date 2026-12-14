# language: Python 3.12, file: src/banking_ai/model_gateway/policies.py
from pydantic import BaseModel, Field

from banking_ai.core.enums import DataClassification, ProviderName


class ProviderPolicy(BaseModel):
    provider: ProviderName
    allowed_classifications: set[DataClassification]
    allowed_models: set[str]
    pinned_default_model: str
    cost_per_1k_input_tokens: float
    cost_per_1k_output_tokens: float
    baseline_latency_ms: int
    enterprise_data_residency: bool = False
    implementation_mode: str = "adapter_with_local_simulation"


DEFAULT_PROVIDER_POLICIES: dict[ProviderName, ProviderPolicy] = {
    ProviderName.AZURE_OPENAI: ProviderPolicy(
        provider=ProviderName.AZURE_OPENAI,
        allowed_classifications={
            DataClassification.PUBLIC,
            DataClassification.INTERNAL,
            DataClassification.CONFIDENTIAL,
            DataClassification.RESTRICTED,
        },
        allowed_models={"gpt-4o-2024-08-06", "gpt-4o-mini-2024-07-18"},
        pinned_default_model="gpt-4o-2024-08-06",
        cost_per_1k_input_tokens=0.005,
        cost_per_1k_output_tokens=0.015,
        baseline_latency_ms=420,
        enterprise_data_residency=True,
    ),
    ProviderName.OLLAMA: ProviderPolicy(
        provider=ProviderName.OLLAMA,
        allowed_classifications={
            DataClassification.PUBLIC,
            DataClassification.INTERNAL,
            DataClassification.CONFIDENTIAL,
            DataClassification.RESTRICTED,
        },
        allowed_models={"llama3.1:8b", "mistral:7b"},
        pinned_default_model="llama3.1:8b",
        cost_per_1k_input_tokens=0.0,
        cost_per_1k_output_tokens=0.0,
        baseline_latency_ms=350,
        enterprise_data_residency=True,
    ),
    ProviderName.BEDROCK: ProviderPolicy(
        provider=ProviderName.BEDROCK,
        allowed_classifications={
            DataClassification.PUBLIC,
            DataClassification.INTERNAL,
            DataClassification.CONFIDENTIAL,
        },
        allowed_models={"anthropic.claude-3-5-sonnet-20240620-v1:0", "meta.llama3-1-70b-instruct-v1:0"},
        pinned_default_model="anthropic.claude-3-5-sonnet-20240620-v1:0",
        cost_per_1k_input_tokens=0.003,
        cost_per_1k_output_tokens=0.015,
        baseline_latency_ms=510,
        enterprise_data_residency=True,
    ),
    ProviderName.ANTHROPIC: ProviderPolicy(
        provider=ProviderName.ANTHROPIC,
        allowed_classifications={DataClassification.PUBLIC, DataClassification.INTERNAL},
        allowed_models={"claude-3-5-sonnet-20241022"},
        pinned_default_model="claude-3-5-sonnet-20241022",
        cost_per_1k_input_tokens=0.003,
        cost_per_1k_output_tokens=0.015,
        baseline_latency_ms=480,
    ),
    ProviderName.OPENAI: ProviderPolicy(
        provider=ProviderName.OPENAI,
        allowed_classifications={DataClassification.PUBLIC, DataClassification.INTERNAL},
        allowed_models={"gpt-4o-2024-08-06", "gpt-4o-mini-2024-07-18"},
        pinned_default_model="gpt-4o-2024-08-06",
        cost_per_1k_input_tokens=0.005,
        cost_per_1k_output_tokens=0.015,
        baseline_latency_ms=450,
    ),
    ProviderName.GEMINI: ProviderPolicy(
        provider=ProviderName.GEMINI,
        allowed_classifications={DataClassification.PUBLIC, DataClassification.INTERNAL},
        allowed_models={"gemini-1.5-pro-002", "gemini-1.5-flash-002"},
        pinned_default_model="gemini-1.5-pro-002",
        cost_per_1k_input_tokens=0.0025,
        cost_per_1k_output_tokens=0.01,
        baseline_latency_ms=390,
    ),
    ProviderName.MISTRAL: ProviderPolicy(
        provider=ProviderName.MISTRAL,
        allowed_classifications={DataClassification.PUBLIC, DataClassification.INTERNAL},
        allowed_models={"mistral-large-2407", "mistral-small-2409"},
        pinned_default_model="mistral-large-2407",
        cost_per_1k_input_tokens=0.002,
        cost_per_1k_output_tokens=0.006,
        baseline_latency_ms=360,
    ),
}


def is_provider_eligible(provider: ProviderName, classification: DataClassification) -> bool:
    policy = DEFAULT_PROVIDER_POLICIES.get(provider)
    if not policy:
        return False
    return classification in policy.allowed_classifications


def eligible_providers_for(classification: DataClassification) -> list[ProviderName]:
    return [
        provider
        for provider, policy in DEFAULT_PROVIDER_POLICIES.items()
        if classification in policy.allowed_classifications
    ]
