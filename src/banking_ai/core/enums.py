# language: Python 3.12, file: src/banking_ai/core/enums.py
from enum import StrEnum


class DataClassification(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class Role(StrEnum):
    EMPLOYEE = "employee"
    OPERATIONS = "operations"
    RISK_ANALYST = "risk_analyst"
    COMPLIANCE_OFFICER = "compliance_officer"
    MODEL_VALIDATOR = "model_validator"
    PLATFORM_ADMIN = "platform_admin"


class RiskTier(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


class ModelLifecycleState(StrEnum):
    PROPOSED = "proposed"
    RISK_CLASSIFIED = "risk_classified"
    DEVELOPMENT = "development"
    VALIDATION = "validation"
    APPROVAL = "approval"
    DEPLOYMENT = "deployment"
    CONTINUOUS_MONITORING = "continuous_monitoring"
    PERIODIC_REVIEW = "periodic_review"
    RETIREMENT = "retirement"


class ProviderName(StrEnum):
    AZURE_OPENAI = "azure_openai"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    BEDROCK = "bedrock"
    OLLAMA = "ollama"
    MISTRAL = "mistral"
