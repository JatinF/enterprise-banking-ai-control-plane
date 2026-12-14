# language: Python 3.12, file: src/banking_ai/agents/supervisor.py
from typing import Any

from pydantic import BaseModel, Field

from banking_ai.core.exceptions import ApprovalRequiredError, PolicyViolationError
from banking_ai.identity.auth import Principal
from banking_ai.mcp.server import mcp_server
from banking_ai.responsible_ai.guardrails import check_prompt_injection


class AgentStepTrace(BaseModel):
    agent: str
    action: str
    outcome: str
    details: dict[str, Any] = Field(default_factory=dict)


class AgentExecutionResult(BaseModel):
    supervisor_route: str
    status: str
    output: dict[str, Any]
    trace: list[AgentStepTrace] = Field(default_factory=list)
    approval_id: str | None = None


class SupervisorAgent:
    """Governed multi-agent supervisor routing across Knowledge, Compliance, Fraud, Document, Risk, and Operations."""

    def run(
        self,
        *,
        task: str,
        principal: Principal,
        correlation_id: str,
        payload: dict[str, Any] | None = None,
        approval_id: str | None = None,
    ) -> AgentExecutionResult:
        guard = check_prompt_injection(task)
        if not guard.allowed:
            raise PolicyViolationError(guard.reason)

        lower = task.lower()
        trace: list[AgentStepTrace] = []
        args = payload or {}

        if "compliance" in lower or "evidence" in lower:
            route = "compliance_agent"
            tool = "generate_compliance_evidence" if "evidence" in lower else "search_banking_policies"
            tool_args = {"query": task, "category": "Compliance"} if tool == "search_banking_policies" else args
        elif "fraud" in lower or "transaction" in lower:
            route = "fraud_review_agent"
            tool = "create_review_request" if "review" in lower else "search_banking_policies"
            tool_args = {"subject": task, **args} if tool == "create_review_request" else {"query": task, "category": "Fraud"}
        elif "document" in lower or "extract" in lower:
            route = "document_agent"
            tool = "get_document_metadata"
            tool_args = {"doc_id": args.get("doc_id", "doc-sample")}
        else:
            route = "banking_knowledge_agent"
            tool = "search_banking_policies"
            tool_args = {"query": task}

        trace.append(AgentStepTrace(agent="supervisor_agent", action="route", outcome=route))

        try:
            tool_out = mcp_server.execute(
                tool_name=tool,
                principal=principal,
                arguments=tool_args,
                correlation_id=correlation_id,
                approval_id=approval_id,
            )
            trace.append(AgentStepTrace(agent=route, action=f"mcp:{tool}", outcome="success"))
            return AgentExecutionResult(
                supervisor_route=route,
                status="completed",
                output=tool_out,
                trace=trace,
            )
        except ApprovalRequiredError as exc:
            trace.append(
                AgentStepTrace(
                    agent=route,
                    action=f"mcp:{tool}",
                    outcome="approval_required",
                    details={"approval_id": exc.approval_id},
                )
            )
            return AgentExecutionResult(
                supervisor_route=route,
                status="pending_human_approval",
                output={"message": exc.message, "approval_id": exc.approval_id},
                trace=trace,
                approval_id=exc.approval_id,
            )


supervisor_agent = SupervisorAgent()
