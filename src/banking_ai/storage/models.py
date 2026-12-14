# language: Python 3.12, file: src/banking_ai/storage/models.py
from sqlalchemy import Boolean, Column, String, Text

from banking_ai.storage.database import Base


class AuditEventORM(Base):
    __tablename__ = "audit_events"

    event_id = Column(String(64), primary_key=True)
    timestamp = Column(String(64), index=True)
    correlation_id = Column(String(64), index=True)
    tenant_id = Column(String(64), index=True)
    actor = Column(String(128))
    action = Column(String(128), index=True)
    resource = Column(String(128))
    outcome = Column(String(64))
    data_classification = Column(String(32))
    metadata_json = Column(Text, default="{}")
    previous_hash = Column(String(128))
    event_hash = Column(String(128))


class ApprovalRequestORM(Base):
    __tablename__ = "approval_requests"

    approval_id = Column(String(64), primary_key=True)
    tenant_id = Column(String(64), index=True)
    requested_by = Column(String(128))
    action_name = Column(String(128))
    risk_tier = Column(String(32))
    payload_digest = Column(String(64))
    payload_json = Column(Text, default="{}")
    status = Column(String(32), index=True)
    consumed = Column(Boolean, default=False)
    decided_by = Column(String(128), nullable=True)
    decision_notes = Column(Text, nullable=True)
    created_at = Column(String(64))
    expires_at = Column(String(64))
    decided_at = Column(String(64), nullable=True)
