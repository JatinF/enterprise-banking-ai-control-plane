# language: Python 3.12, file: src/banking_ai/audit/logger.py
import hashlib
import json
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class AuditEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    correlation_id: str
    tenant_id: str
    actor: str
    action: str
    resource: str
    outcome: str
    data_classification: str = "internal"
    metadata: dict[str, Any] = Field(default_factory=dict)
    previous_hash: str = ""
    event_hash: str = ""


class AuditLogger:
    """Tamper-evident hash-chained audit log for governed banking AI actions."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []
        self._last_hash: str = "GENESIS"

    def record(
        self,
        *,
        correlation_id: str,
        tenant_id: str,
        actor: str,
        action: str,
        resource: str,
        outcome: str,
        data_classification: str = "internal",
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            correlation_id=correlation_id,
            tenant_id=tenant_id,
            actor=actor,
            action=action,
            resource=resource,
            outcome=outcome,
            data_classification=data_classification,
            metadata=metadata or {},
            previous_hash=self._last_hash,
        )
        payload = json.dumps(
            {
                "event_id": event.event_id,
                "timestamp": event.timestamp,
                "correlation_id": event.correlation_id,
                "tenant_id": event.tenant_id,
                "actor": event.actor,
                "action": event.action,
                "resource": event.resource,
                "outcome": event.outcome,
                "previous_hash": event.previous_hash,
            },
            sort_keys=True,
        )
        event.event_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        self._last_hash = event.event_hash
        self._events.append(event)
        return event

    def list_events(
        self,
        *,
        tenant_id: str | None = None,
        action: str | None = None,
        limit: int = 100,
    ) -> list[AuditEvent]:
        events = self._events
        if tenant_id:
            events = [e for e in events if e.tenant_id == tenant_id]
        if action:
            events = [e for e in events if e.action == action]
        return list(reversed(events[-limit:]))

    def verify_chain(self) -> bool:
        expected_prev = "GENESIS"
        for event in self._events:
            if event.previous_hash != expected_prev:
                return False
            payload = json.dumps(
                {
                    "event_id": event.event_id,
                    "timestamp": event.timestamp,
                    "correlation_id": event.correlation_id,
                    "tenant_id": event.tenant_id,
                    "actor": event.actor,
                    "action": event.action,
                    "resource": event.resource,
                    "outcome": event.outcome,
                    "previous_hash": event.previous_hash,
                },
                sort_keys=True,
            )
            computed = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            if computed != event.event_hash:
                return False
            expected_prev = event.event_hash
        return True


audit_logger = AuditLogger()
