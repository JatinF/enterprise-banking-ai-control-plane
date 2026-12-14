# language: Python 3.12, file: src/banking_ai/governance/approvals/workflow.py
import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from banking_ai.core.enums import ApprovalStatus, RiskTier, Role
from banking_ai.core.exceptions import AuthorizationError, PolicyViolationError
from banking_ai.identity.auth import Principal
from banking_ai.storage.database import Base, SessionLocal, get_engine
from banking_ai.storage.models import ApprovalRequestORM


def compute_payload_digest(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class ApprovalRequest(BaseModel):
    approval_id: str = Field(default_factory=lambda: f"apr-{uuid4().hex[:8]}")
    tenant_id: str
    requested_by: str
    action_name: str
    risk_tier: RiskTier
    payload_digest: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)
    status: ApprovalStatus = ApprovalStatus.PENDING
    consumed: bool = False
    decided_by: str | None = None
    decision_notes: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    expires_at: str = Field(
        default_factory=lambda: (datetime.now(UTC) + timedelta(hours=24)).isoformat()
    )
    decided_at: str | None = None


class ApprovalWorkflowManager:
    """Transactional, payload-bound, non-reusable maker-checker approval manager."""

    def __init__(self) -> None:
        Base.metadata.create_all(bind=get_engine())

    def _to_model(self, row: ApprovalRequestORM) -> ApprovalRequest:
        return ApprovalRequest(
            approval_id=row.approval_id,
            tenant_id=row.tenant_id,
            requested_by=row.requested_by,
            action_name=row.action_name,
            risk_tier=RiskTier(row.risk_tier),
            payload_digest=row.payload_digest,
            payload=json.loads(row.payload_json or "{}"),
            status=ApprovalStatus(row.status),
            consumed=row.consumed,
            decided_by=row.decided_by,
            decision_notes=row.decision_notes,
            created_at=row.created_at,
            expires_at=row.expires_at,
            decided_at=row.decided_at,
        )

    def submit(
        self,
        *,
        tenant_id: str,
        requested_by: str,
        action_name: str,
        risk_tier: RiskTier,
        payload: dict[str, Any],
        ttl_minutes: int = 60,
    ) -> ApprovalRequest:
        now = datetime.now(UTC)
        digest = compute_payload_digest(payload)
        req = ApprovalRequest(
            tenant_id=tenant_id,
            requested_by=requested_by,
            action_name=action_name,
            risk_tier=risk_tier,
            payload_digest=digest,
            payload=payload,
            created_at=now.isoformat(),
            expires_at=(now + timedelta(minutes=ttl_minutes)).isoformat(),
        )
        with SessionLocal() as db:
            db.add(
                ApprovalRequestORM(
                    approval_id=req.approval_id,
                    tenant_id=req.tenant_id,
                    requested_by=req.requested_by,
                    action_name=req.action_name,
                    risk_tier=req.risk_tier.value,
                    payload_digest=req.payload_digest,
                    payload_json=json.dumps(req.payload, sort_keys=True),
                    status=req.status.value,
                    consumed=False,
                    created_at=req.created_at,
                    expires_at=req.expires_at,
                )
            )
            db.commit()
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
            raise AuthorizationError(
                "Only Compliance Officer, Model Validator, or Platform Admin may decide approvals"
            )
        with SessionLocal() as db:
            row = db.get(ApprovalRequestORM, approval_id)
            if row is None:
                raise PolicyViolationError(f"Approval '{approval_id}' not found")
            if row.tenant_id != principal.tenant_id and Role.PLATFORM_ADMIN not in principal.roles:
                raise AuthorizationError("Cross-tenant approval decision prohibited")
            if row.requested_by == principal.subject:
                raise AuthorizationError("Maker-checker violation: self-approval is prohibited")
            if row.status != ApprovalStatus.PENDING.value:
                raise PolicyViolationError(f"Approval '{approval_id}' is already {row.status}")
            row.status = ApprovalStatus.APPROVED.value if approve else ApprovalStatus.REJECTED.value
            row.decided_by = principal.subject
            row.decision_notes = notes
            row.decided_at = datetime.now(UTC).isoformat()
            db.commit()
            db.refresh(row)
            return self._to_model(row)

    def verify_and_consume(
        self,
        approval_id: str,
        *,
        tenant_id: str,
        requested_by: str,
        action_name: str,
        payload: dict[str, Any],
    ) -> ApprovalRequest:
        """Atomically verify tenant, requester, action, payload digest, expiry, and single-use."""
        expected_digest = compute_payload_digest(payload)
        with SessionLocal() as db:
            row = db.get(ApprovalRequestORM, approval_id)
            if row is None:
                raise PolicyViolationError(f"Approval '{approval_id}' not found")
            if row.status != ApprovalStatus.APPROVED.value:
                raise PolicyViolationError(f"Approval '{approval_id}' is not approved")
            if row.consumed:
                raise PolicyViolationError(f"Approval '{approval_id}' has already been consumed")
            if datetime.fromisoformat(row.expires_at) < datetime.now(UTC):
                row.status = ApprovalStatus.EXPIRED.value
                db.commit()
                raise PolicyViolationError(f"Approval '{approval_id}' has expired")
            if (
                row.tenant_id != tenant_id
                or row.requested_by != requested_by
                or row.action_name != action_name
                or row.payload_digest != expected_digest
            ):
                raise PolicyViolationError(
                    "Approval binding mismatch (tenant, requester, action, or payload digest)"
                )
            row.consumed = True
            db.commit()
            db.refresh(row)
            return self._to_model(row)

    def get(self, approval_id: str) -> ApprovalRequest | None:
        with SessionLocal() as db:
            row = db.get(ApprovalRequestORM, approval_id)
            return self._to_model(row) if row else None

    def list_all(self, tenant_id: str | None = None) -> list[ApprovalRequest]:
        with SessionLocal() as db:
            query = db.query(ApprovalRequestORM)
            if tenant_id:
                query = query.filter(ApprovalRequestORM.tenant_id == tenant_id)
            return [self._to_model(r) for r in query.all()]


approval_manager = ApprovalWorkflowManager()
