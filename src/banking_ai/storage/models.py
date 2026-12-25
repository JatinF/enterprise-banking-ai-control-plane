# language: Python 3.12, file: src/banking_ai/storage/models.py
from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from banking_ai.storage.database import Base


class AuditEventORM(Base):
    __tablename__ = "audit_events"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    timestamp: Mapped[str] = mapped_column(String(64), index=True, nullable=True)
    correlation_id: Mapped[str] = mapped_column(String(64), index=True, nullable=True)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=True)
    actor: Mapped[str] = mapped_column(String(128), nullable=True)
    action: Mapped[str] = mapped_column(String(128), index=True, nullable=True)
    resource: Mapped[str] = mapped_column(String(128), nullable=True)
    outcome: Mapped[str] = mapped_column(String(64), nullable=True)
    data_classification: Mapped[str] = mapped_column(String(32), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}", nullable=True)
    previous_hash: Mapped[str] = mapped_column(String(128), nullable=True)
    event_hash: Mapped[str] = mapped_column(String(128), nullable=True)


class ApprovalRequestORM(Base):
    __tablename__ = "approval_requests"

    approval_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=True)
    requested_by: Mapped[str] = mapped_column(String(128), nullable=True)
    action_name: Mapped[str] = mapped_column(String(128), nullable=True)
    risk_tier: Mapped[str] = mapped_column(String(32), nullable=True)
    payload_digest: Mapped[str] = mapped_column(String(64), nullable=True)
    payload_json: Mapped[str] = mapped_column(Text, default="{}", nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=True)
    consumed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=True)
    decided_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    decision_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(String(64), nullable=True)
    expires_at: Mapped[str] = mapped_column(String(64), nullable=True)
    decided_at: Mapped[str | None] = mapped_column(String(64), nullable=True)
