# language: Python 3.12, file: src/banking_ai/mcp/server.py
from collections.abc import Callable
from typing import Any

from banking_ai.audit.logger import audit_logger
from banking_ai.authorization.rbac import can_access_classification, require_any_role
from banking_ai.core.exceptions import (
    ApprovalRequiredError,
    AuthorizationError,
    PolicyViolationError,
)
from banking_ai.governance.approvals.workflow import approval_manager
from banking_ai.identity.auth import Principal
from banking_ai.mcp.registry import MCP_TOOL_REGISTRY
from banking_ai.observability.telemetry import MCP_TOOL_CALLS_TOTAL
from banking_ai.rag.retrieval.hybrid_search import rag_index


class GovernedMCPServer:
    """Executes allowlisted MCP tools with RBAC, classification checks, human approval gates, and audit."""

    def __init__(self) -> None:
        self._handlers: dict[str, Callable[[Principal, dict[str, Any]], dict[str, Any]]] = {
            "search_banking_policies": self._handle_search_policies,
            "retrieve_document": self._handle_retrieve_document,
            "get_document_metadata": self._handle_doc_metadata,
            "create_review_request": self._handle_create_review,
            "submit_approval_request": self._handle_submit_approval,
            "get_approval_status": self._handle_get_approval,
            "record_audit_event": self._handle_record_audit,
            "generate_compliance_evidence": self._handle_compliance_evidence,
        }

    def register_handler(
        self, tool_name: str, handler: Callable[[Principal, dict[str, Any]], dict[str, Any]]
    ) -> None:
        self._handlers[tool_name] = handler

    def execute(
        self,
        *,
        tool_name: str,
        principal: Principal,
        arguments: dict[str, Any],
        correlation_id: str,
        approval_id: str | None = None,
    ) -> dict[str, Any]:
        spec = MCP_TOOL_REGISTRY.get(tool_name)
        if spec is None:
            MCP_TOOL_CALLS_TOTAL.labels(tool_name=tool_name, outcome="denied_unknown").inc()
            raise PolicyViolationError(f"Tool '{tool_name}' is not allowlisted in MCP registry")

        try:
            require_any_role(principal, spec.permitted_roles)
        except AuthorizationError:
            MCP_TOOL_CALLS_TOTAL.labels(tool_name=tool_name, outcome="denied_rbac").inc()
            audit_logger.record(
                correlation_id=correlation_id,
                tenant_id=principal.tenant_id,
                actor=principal.subject,
                action=f"mcp:{tool_name}",
                resource=tool_name,
                outcome="denied_rbac",
                data_classification=spec.data_classification.value,
            )
            raise

        if not can_access_classification(principal, spec.data_classification):
            MCP_TOOL_CALLS_TOTAL.labels(tool_name=tool_name, outcome="denied_classification").inc()
            raise PolicyViolationError(
                f"Principal '{principal.subject}' cannot access '{spec.data_classification.value}' tool '{tool_name}'"
            )

        if spec.requires_human_approval:
            if not approval_id:
                pending = approval_manager.submit(
                    tenant_id=principal.tenant_id,
                    requested_by=principal.subject,
                    action_name=f"mcp:{tool_name}",
                    risk_tier=spec.risk_tier,
                    payload=arguments,
                )
                MCP_TOOL_CALLS_TOTAL.labels(tool_name=tool_name, outcome="approval_required").inc()
                audit_logger.record(
                    correlation_id=correlation_id,
                    tenant_id=principal.tenant_id,
                    actor=principal.subject,
                    action=f"mcp:{tool_name}",
                    resource=pending.approval_id,
                    outcome="approval_required",
                    data_classification=spec.data_classification.value,
                )
                raise ApprovalRequiredError(
                    f"Tool '{tool_name}' requires human approval before execution.",
                    approval_id=pending.approval_id,
                )
            approval_manager.verify_and_consume(
                approval_id,
                tenant_id=principal.tenant_id,
                requested_by=principal.subject,
                action_name=f"mcp:{tool_name}",
                payload=arguments,
            )

        handler = self._handlers.get(tool_name)
        if handler is None:
            return {"tool": tool_name, "status": "simulated_ok", "arguments": arguments}

        result = handler(principal, arguments)
        MCP_TOOL_CALLS_TOTAL.labels(tool_name=tool_name, outcome="success").inc()
        audit_logger.record(
            correlation_id=correlation_id,
            tenant_id=principal.tenant_id,
            actor=principal.subject,
            action=f"mcp:{tool_name}",
            resource=tool_name,
            outcome="success",
            data_classification=spec.data_classification.value,
            metadata={"approval_id": approval_id},
        )
        return result

    def _handle_search_policies(self, principal: Principal, args: dict[str, Any]) -> dict[str, Any]:
        ans = rag_index.answer_question(
            str(args.get("query", "")),
            principal=principal,
            category=args.get("category"),
        )
        return ans.model_dump()

    def _handle_retrieve_document(self, principal: Principal, args: dict[str, Any]) -> dict[str, Any]:
        doc_id = str(args.get("doc_id", ""))
        hits = rag_index.search(doc_id, principal=principal, top_k=1)
        return {"doc_id": doc_id, "found": bool(hits), "matches": [h.model_dump() for h in hits]}

    def _handle_doc_metadata(self, principal: Principal, args: dict[str, Any]) -> dict[str, Any]:
        return {
            "doc_id": args.get("doc_id", "unknown"),
            "tenant_id": principal.tenant_id,
            "classification": "internal",
            "status": "indexed",
        }

    def _handle_create_review(self, principal: Principal, args: dict[str, Any]) -> dict[str, Any]:
        return {
            "review_ticket_id": f"REV-{principal.tenant_id[-4:].upper()}-001",
            "status": "queued_for_human_review",
            "subject": args.get("subject", "Synthetic review"),
        }

    def _handle_submit_approval(self, principal: Principal, args: dict[str, Any]) -> dict[str, Any]:
        from banking_ai.core.enums import RiskTier

        req = approval_manager.submit(
            tenant_id=principal.tenant_id,
            requested_by=principal.subject,
            action_name=str(args.get("action_name", "custom_action")),
            risk_tier=RiskTier(args.get("risk_tier", "medium")),
            payload=args.get("payload", {}),
        )
        return req.model_dump()

    def _handle_get_approval(self, _principal: Principal, args: dict[str, Any]) -> dict[str, Any]:
        req = approval_manager.get(str(args.get("approval_id", "")))
        return req.model_dump() if req else {"found": False}

    def _handle_record_audit(self, principal: Principal, args: dict[str, Any]) -> dict[str, Any]:
        ev = audit_logger.record(
            correlation_id=str(args.get("correlation_id", "mcp-audit")),
            tenant_id=principal.tenant_id,
            actor=principal.subject,
            action=str(args.get("action", "custom_audit")),
            resource=str(args.get("resource", "system")),
            outcome=str(args.get("outcome", "recorded")),
        )
        return ev.model_dump()

    def _handle_compliance_evidence(self, principal: Principal, _args: dict[str, Any]) -> dict[str, Any]:
        return {
            "tenant_id": principal.tenant_id,
            "audit_chain_valid": audit_logger.verify_chain(),
            "event_count": len(audit_logger.list_events(tenant_id=principal.tenant_id)),
        }


mcp_server = GovernedMCPServer()
