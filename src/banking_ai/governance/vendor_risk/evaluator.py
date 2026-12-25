# language: Python 3.12, file: src/banking_ai/governance/vendor_risk/evaluator.py
from collections.abc import Mapping

from pydantic import BaseModel

WEIGHTS: dict[str, float] = {
    "accuracy": 0.20,
    "security": 0.20,
    "privacy": 0.15,
    "groundedness": 0.10,
    "reliability": 0.10,
    "cost_efficiency": 0.10,
    "latency": 0.05,
    "explainability": 0.05,
    "integration": 0.05,
}


class VendorScorecard(BaseModel):
    provider: str
    verification_status: str
    approval_status: str
    allowed_data_classifications: list[str]
    dimension_scores: dict[str, float]
    weighted_score: float


def compute_weighted_score(scores: Mapping[str, float]) -> float:
    total = sum(scores.get(dim, 0.0) * weight for dim, weight in WEIGHTS.items())
    return round(total, 2)


def get_vendor_scorecards() -> list[VendorScorecard]:
    raw = [
        (
            "azure_openai",
            "adapter_and_local_simulation_tested",
            "approved_enterprise",
            ["public", "internal", "confidential", "restricted"],
            {
                "accuracy": 92,
                "security": 95,
                "privacy": 95,
                "groundedness": 90,
                "reliability": 92,
                "cost_efficiency": 78,
                "latency": 84,
                "explainability": 75,
                "integration": 96,
            },
        ),
        (
            "ollama",
            "local_simulation_tested",
            "approved_private_local",
            ["public", "internal", "confidential", "restricted"],
            {
                "accuracy": 78,
                "security": 94,
                "privacy": 98,
                "groundedness": 80,
                "reliability": 82,
                "cost_efficiency": 98,
                "latency": 86,
                "explainability": 82,
                "integration": 85,
            },
        ),
        (
            "bedrock",
            "adapter_only_unverified_live",
            "conditional_confidential",
            ["public", "internal", "confidential"],
            {
                "accuracy": 90,
                "security": 92,
                "privacy": 90,
                "groundedness": 88,
                "reliability": 90,
                "cost_efficiency": 82,
                "latency": 80,
                "explainability": 76,
                "integration": 82,
            },
        ),
        (
            "anthropic",
            "adapter_only_unverified_live",
            "restricted_internal_only",
            ["public", "internal"],
            {
                "accuracy": 93,
                "security": 85,
                "privacy": 82,
                "groundedness": 91,
                "reliability": 88,
                "cost_efficiency": 80,
                "latency": 82,
                "explainability": 78,
                "integration": 84,
            },
        ),
    ]
    return [
        VendorScorecard(
            provider=prov,
            verification_status=status,
            approval_status=approval,
            allowed_data_classifications=classes,
            dimension_scores={name: float(score) for name, score in dims.items()},
            weighted_score=compute_weighted_score(dims),
        )
        for prov, status, approval, classes, dims in raw
    ]
