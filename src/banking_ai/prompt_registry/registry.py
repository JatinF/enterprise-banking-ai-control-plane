# language: Python 3.12, file: src/banking_ai/prompt_registry/registry.py
from pydantic import BaseModel, Field

from banking_ai.core.enums import RiskTier


class PromptVersion(BaseModel):
    prompt_id: str
    version: str
    owner: str
    supported_models: list[str]
    risk_classification: RiskTier
    approval_status: str = "approved"
    rollback_version: str | None = None
    template: str
    evaluation_results: dict[str, float] = Field(default_factory=dict)


class PromptRegistry:
    def __init__(self) -> None:
        self._prompts: dict[str, PromptVersion] = {
            "banking-rag-qa:1.0.0": PromptVersion(
                prompt_id="banking-rag-qa",
                version="1.0.0",
                owner="enterprise-genai-platform",
                supported_models=["gpt-4o-2024-08-06", "llama3.1:8b"],
                risk_classification=RiskTier.MEDIUM,
                template=(
                    "Answer strictly using authorized banking policy excerpts. "
                    "Include doc_id citations. Abstain if evidence is insufficient."
                ),
                evaluation_results={"groundedness": 0.94, "citation_validity": 1.0},
            ),
            "fraud-review-summary:1.0.0": PromptVersion(
                prompt_id="fraud-review-summary",
                version="1.0.0",
                owner="financial-ai-engineering",
                supported_models=["gpt-4o-2024-08-06"],
                risk_classification=RiskTier.HIGH,
                template=(
                    "Summarize synthetic fraud risk factors and SHAP feature contributions "
                    "for Tier-2 human analyst review. Never recommend autonomous account closure."
                ),
                evaluation_results={"groundedness": 0.96, "policy_compliance": 1.0},
            ),
        }

    def list_prompts(self) -> list[PromptVersion]:
        return list(self._prompts.values())

    def get(self, prompt_id: str, version: str) -> PromptVersion | None:
        return self._prompts.get(f"{prompt_id}:{version}")


prompt_registry = PromptRegistry()
