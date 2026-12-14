# language: Python 3.12, file: src/banking_ai/mcp/registry.py
from pydantic import BaseModel, Field

from banking_ai.core.enums import DataClassification, RiskTier, Role


class MCPToolSpec(BaseModel):
    name: str
    description: str
    permitted_roles: list[Role]
    data_classification: DataClassification
    risk_tier: RiskTier
    requires_human_approval: bool = False
    timeout_seconds: int = 15
    audit_required: bool = True
    input_schema: dict = Field(default_factory=dict)
    output_schema: dict = Field(default_factory=dict)


MCP_TOOL_REGISTRY: dict[str, MCPToolSpec] = {
    "search_banking_policies": MCPToolSpec(
        name="search_banking_policies",
        description="Search authorized synthetic banking policies via hybrid RAG.",
        permitted_roles=[Role.EMPLOYEE, Role.OPERATIONS, Role.RISK_ANALYST, Role.COMPLIANCE_OFFICER, Role.PLATFORM_ADMIN],
        data_classification=DataClassification.INTERNAL,
        risk_tier=RiskTier.LOW,
        input_schema={"query": "string", "category": "string?"},
        output_schema={"citations": "list"},
    ),
    "retrieve_document": MCPToolSpec(
        name="retrieve_document",
        description="Retrieve an authorized synthetic policy or banking document by ID.",
        permitted_roles=[Role.EMPLOYEE, Role.OPERATIONS, Role.RISK_ANALYST, Role.COMPLIANCE_OFFICER, Role.PLATFORM_ADMIN],
        data_classification=DataClassification.INTERNAL,
        risk_tier=RiskTier.LOW,
    ),
    "get_document_metadata": MCPToolSpec(
        name="get_document_metadata",
        description="Retrieve document classification, lineage, and version metadata.",
        permitted_roles=[Role.OPERATIONS, Role.COMPLIANCE_OFFICER, Role.PLATFORM_ADMIN],
        data_classification=DataClassification.INTERNAL,
        risk_tier=RiskTier.LOW,
    ),
    "extract_financial_document": MCPToolSpec(
        name="extract_financial_document",
        description="Run Intelligent Document Processing on a synthetic financial document.",
        permitted_roles=[Role.OPERATIONS, Role.RISK_ANALYST, Role.COMPLIANCE_OFFICER, Role.PLATFORM_ADMIN],
        data_classification=DataClassification.CONFIDENTIAL,
        risk_tier=RiskTier.MEDIUM,
    ),
    "score_synthetic_transaction": MCPToolSpec(
        name="score_synthetic_transaction",
        description="Score a synthetic banking transaction for fraud risk and SHAP explanation.",
        permitted_roles=[Role.RISK_ANALYST, Role.COMPLIANCE_OFFICER, Role.PLATFORM_ADMIN],
        data_classification=DataClassification.CONFIDENTIAL,
        risk_tier=RiskTier.MEDIUM,
    ),
    "retrieve_model_inventory": MCPToolSpec(
        name="retrieve_model_inventory",
        description="List registered AI/ML models and their risk classifications.",
        permitted_roles=[Role.RISK_ANALYST, Role.COMPLIANCE_OFFICER, Role.MODEL_VALIDATOR, Role.PLATFORM_ADMIN],
        data_classification=DataClassification.INTERNAL,
        risk_tier=RiskTier.LOW,
    ),
    "retrieve_model_validation_report": MCPToolSpec(
        name="retrieve_model_validation_report",
        description="Fetch independent model validation evidence for a model version.",
        permitted_roles=[Role.COMPLIANCE_OFFICER, Role.MODEL_VALIDATOR, Role.PLATFORM_ADMIN],
        data_classification=DataClassification.CONFIDENTIAL,
        risk_tier=RiskTier.MEDIUM,
    ),
    "create_review_request": MCPToolSpec(
        name="create_review_request",
        description="Create a simulated human review ticket for fraud or document exceptions.",
        permitted_roles=[Role.OPERATIONS, Role.RISK_ANALYST, Role.COMPLIANCE_OFFICER, Role.PLATFORM_ADMIN],
        data_classification=DataClassification.CONFIDENTIAL,
        risk_tier=RiskTier.HIGH,
        requires_human_approval=True,
    ),
    "submit_approval_request": MCPToolSpec(
        name="submit_approval_request",
        description="Submit a governed workflow action to the human approval center.",
        permitted_roles=[Role.OPERATIONS, Role.RISK_ANALYST, Role.COMPLIANCE_OFFICER, Role.PLATFORM_ADMIN],
        data_classification=DataClassification.CONFIDENTIAL,
        risk_tier=RiskTier.MEDIUM,
    ),
    "get_approval_status": MCPToolSpec(
        name="get_approval_status",
        description="Check the status of a human approval request.",
        permitted_roles=[Role.OPERATIONS, Role.RISK_ANALYST, Role.COMPLIANCE_OFFICER, Role.MODEL_VALIDATOR, Role.PLATFORM_ADMIN],
        data_classification=DataClassification.INTERNAL,
        risk_tier=RiskTier.LOW,
    ),
    "record_audit_event": MCPToolSpec(
        name="record_audit_event",
        description="Write a tamper-evident governance audit event.",
        permitted_roles=[Role.OPERATIONS, Role.RISK_ANALYST, Role.COMPLIANCE_OFFICER, Role.MODEL_VALIDATOR, Role.PLATFORM_ADMIN],
        data_classification=DataClassification.INTERNAL,
        risk_tier=RiskTier.LOW,
    ),
    "generate_compliance_evidence": MCPToolSpec(
        name="generate_compliance_evidence",
        description="Compile audit, validation, and policy evidence bundle.",
        permitted_roles=[Role.COMPLIANCE_OFFICER, Role.MODEL_VALIDATOR, Role.PLATFORM_ADMIN],
        data_classification=DataClassification.RESTRICTED,
        risk_tier=RiskTier.HIGH,
        requires_human_approval=True,
    ),
}
