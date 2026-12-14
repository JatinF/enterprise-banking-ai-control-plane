# language: Python 3.12, file: src/banking_ai/governance/approvals/workflow.py
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from banking_ai.core.enums import ApprovalStatus, RiskTier, Role
from banking_ai.core.exceptions import AuthorizationError
from banking_ai.identity.auth import Principal


class ApprovalRequest(BaseModel):
    approval_id: str = Field(default_factory=lambda: f"apr-{uuid4().hex[:8]}")
    tenant_id: str
    requested_by: str
    action_name: str
    risk_tier: RiskTier
    payload: dict[str, Any] = Field(default_factory=dict)
    status: ApprovalStatus = ApprovalStatus.PENDING
    decided_by: str | None = None
    decision_notes: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    decided_at: str | None = None


class ApprovalWorkflowManager:
    def __init__(self) -> None:
        self._requests: dict[str, ApprovalRequest] = {}

    def submit(
        self,
        *,
        tenant_id: str,
        requested_by: str,
        action_name: str,
        risk_tier: RiskTier,
        payload: dict[str, Any],
    ) -> ApprovalRequest:
        req = ApprovalRequest(
            tenant_id=tenant_id,
            requested_by=requested_by,
            action_name=action_name,
            risk_tier=risk_tier,
            payload=payload,
        )
        self._requests[req.approval_id] = req
        return req

    def decide(
        self,
        approval_id: str,
        *,
        principal: Principal,
        approve: bool,
        notes: str = "",
    ) -> ApprovalRequest:
        allowed_approvers = {Role.COMPLIANCE_OFFICER, Role.MODEL_VALIDATOR, Role.PLATFORM_ADMIN}
        if not (set(principal.roles) & allowed_approvers):
            raise AuthorizationError("Only Compliance Officer, Model Validator, or Platform Admin may decide approvals")
        req = self._requests[approval_id]
        if req.tenant_id != principal.tenant_id and Role.PLATFORM_ADMIN not in principal.roles:
            raise AuthorizationError("Cross-tenant approval decision prohibited")
        req.status = ApprovalStatus.APPROVED if approve else ApprovalStatus.REJECTED
        req.decided_by = principal.subject
        req.decision_notes = notes
        req.decided_at = datetime.now(UTC).isoformat()
        return req

    def get(self, approval_id: str) -> ApprovalRequest | None:
        return self._requests.get(approval_id)

    def list_all(self, tenant_id: str | None = None) -> list[ApprovalRequest]:
        items = list(self._requests.values())
        if tenant_id:
            items = [i for i in items if i.tenant_id == tenant_id]
        return items


approval_manager = ApprovalWorkflowManager()
