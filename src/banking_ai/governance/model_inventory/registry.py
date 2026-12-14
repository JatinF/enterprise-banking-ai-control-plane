# language: Python 3.12, file: src/banking_ai/governance/model_inventory/registry.py
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from banking_ai.core.enums import ModelLifecycleState, RiskTier


class ModelRecord(BaseModel):
    model_id: str
    version: str
    owner: str
    business_use_case: str
    risk_tier: RiskTier
    deployment_status: str = "pending_validation"
    lifecycle_state: ModelLifecycleState = ModelLifecycleState.VALIDATION
    training_dataset_version: str = "synthetic-v1"
    validation_status: str = "pending"
    human_oversight_required: bool = True
    approved_providers: list[str] = Field(default_factory=list)
    known_limitations: list[str] = Field(default_factory=list)
    monitoring_requirements: list[str] = Field(default_factory=list)
    approval_records: list[dict[str, Any]] = Field(default_factory=list)
    updated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class ModelInventoryRegistry:
    """Banking Model Risk Management (MRM) inventory and lifecycle control plane."""

    def __init__(self) -> None:
        self._models: dict[str, ModelRecord] = {}
        self._seed_defaults()

    def _seed_defaults(self) -> None:
        self.register(
            ModelRecord(
                model_id="fraud-risk-classifier",
                version="1.0.0",
                owner="financial-ai-engineering",
                business_use_case="synthetic fraud review",
                risk_tier=RiskTier.HIGH,
                deployment_status="approved_for_shadow_review",
                lifecycle_state=ModelLifecycleState.CONTINUOUS_MONITORING,
                training_dataset_version="synthetic-v1",
                validation_status="validated",
                human_oversight_required=True,
                approved_providers=["azure_ml", "local_sklearn"],
                known_limitations=["Trained on 100% synthetic transactions; requires human review."],
                monitoring_requirements=["PR-AUC >= 0.75", "Weekly PSI drift check", "FPR <= 0.15"],
            )
        )
        self.register(
            ModelRecord(
                model_id="banking-policy-rag-assistant",
                version="1.0.0",
                owner="enterprise-genai-platform",
                business_use_case="banking policy knowledge assistant",
                risk_tier=RiskTier.MEDIUM,
                deployment_status="active_governed",
                lifecycle_state=ModelLifecycleState.CONTINUOUS_MONITORING,
                training_dataset_version="synthetic-policies-v1",
                validation_status="validated",
                human_oversight_required=False,
                approved_providers=["azure_openai", "ollama"],
                known_limitations=["Abstains when retrieval confidence is below 0.15."],
                monitoring_requirements=["Groundedness >= 0.80", "Citation validity 100%"],
            )
        )

    def register(self, record: ModelRecord) -> ModelRecord:
        self._models[record.model_id] = record
        return record

    def get(self, model_id: str) -> ModelRecord | None:
        return self._models.get(model_id)

    def list_models(self) -> list[ModelRecord]:
        return list(self._models.values())

    def record_validation(
        self, model_id: str, *, validator: str, passed: bool, metrics: dict[str, Any], notes: str = ""
    ) -> ModelRecord:
        model = self._models[model_id]
        model.validation_status = "validated" if passed else "rejected"
        model.lifecycle_state = (
            ModelLifecycleState.APPROVAL if passed else ModelLifecycleState.DEVELOPMENT
        )
        model.approval_records.append(
            {
                "validator": validator,
                "passed": passed,
                "metrics": metrics,
                "notes": notes,
                "timestamp": datetime.now(UTC).isoformat(),
            }
        )
        model.updated_at = datetime.now(UTC).isoformat()
        return model


model_inventory = ModelInventoryRegistry()
