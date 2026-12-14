# language: Python 3.12, file: apps/api/main.py
import time
from collections import defaultdict, deque
from typing import Annotated, Any
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from apps.api.dependencies import get_current_principal
from banking_ai.agents.supervisor import supervisor_agent
from banking_ai.audit.logger import audit_logger
from banking_ai.authorization.rbac import require_permission
from banking_ai.configuration.settings import get_settings
from banking_ai.core.enums import DataClassification, ProviderName, Role
from banking_ai.core.exceptions import AuthenticationError, BankingAIError
from banking_ai.documents.processor import document_processor
from banking_ai.evaluation.factory import run_platform_evaluation
from banking_ai.fraud.inference.scorer import TransactionInput, fraud_engine
from banking_ai.governance.approvals.workflow import approval_manager
from banking_ai.governance.model_inventory.registry import model_inventory
from banking_ai.governance.vendor_risk.evaluator import get_vendor_scorecards
from banking_ai.identity.auth import Principal, create_access_token
from banking_ai.model_gateway.cost_tracker import cost_tracker
from banking_ai.model_gateway.providers.base import LLMRequest
from banking_ai.model_gateway.router import model_gateway
from banking_ai.observability.telemetry import (
    API_REQUEST_LATENCY_SECONDS,
    API_REQUESTS_TOTAL,
    render_prometheus_metrics,
)
from banking_ai.prompt_registry.registry import prompt_registry
from banking_ai.rag.retrieval.hybrid_search import rag_index
from banking_ai.responsible_ai.guardrails import check_prompt_injection

settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Enterprise Banking AI Control Plane API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Correlation-ID", "Idempotency-Key"],
)

# Tenant-scoped idempotency store: (tenant_id, idempotency_key) -> response
_IDEMPOTENCY_CACHE: dict[tuple[str, str], dict[str, Any]] = {}
_RATE_LIMIT_BUCKETS: dict[str, deque[float]] = defaultdict(deque)

CurrentPrincipal = Annotated[Principal, Depends(get_current_principal)]


@app.middleware("http")
async def security_and_observability_middleware(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid4()))
    request.state.correlation_id = correlation_id

    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > settings.max_request_body_bytes:
        return JSONResponse(status_code=413, content={"error": "payload_too_large"})

    client_key = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = _RATE_LIMIT_BUCKETS[client_key]
    while bucket and now - bucket[0] > 60.0:
        bucket.popleft()
    if len(bucket) >= settings.rate_limit_requests_per_minute:
        return JSONResponse(status_code=429, content={"error": "rate_limit_exceeded"})
    bucket.append(now)

    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    response.headers["X-Correlation-ID"] = correlation_id
    API_REQUESTS_TOTAL.labels(
        method=request.method, path=request.url.path, status=str(response.status_code)
    ).inc()
    API_REQUEST_LATENCY_SECONDS.labels(method=request.method, path=request.url.path).observe(elapsed)
    return response


@app.exception_handler(BankingAIError)
async def banking_ai_exception_handler(_request: Request, exc: BankingAIError):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.code, "detail": exc.message})


class DevTokenRequest(BaseModel):
    subject: str = "analyst-01"
    tenant_id: str = "tenant-retail-bank"
    roles: list[Role] = Field(default_factory=lambda: [Role.COMPLIANCE_OFFICER])


class ChatRequest(BaseModel):
    query: str
    category: str | None = None
    data_classification: DataClassification = DataClassification.INTERNAL
    preferred_provider: ProviderName | None = None


class SearchRequest(BaseModel):
    query: str
    category: str | None = None
    top_k: int = 5


class AgentRunRequest(BaseModel):
    task: str
    payload: dict[str, Any] = Field(default_factory=dict)
    approval_id: str | None = None


class DocumentProcessRequest(BaseModel):
    document_id: str
    content: str


class ApprovalDecisionRequest(BaseModel):
    approve: bool
    notes: str = ""


@app.get("/health/live")
def health_live() -> dict[str, str]:
    return {"status": "live", "profile": settings.deployment_profile}


@app.get("/health/ready")
def health_ready() -> dict[str, Any]:
    return {
        "status": "ready",
        "audit_chain_valid": audit_logger.verify_chain(),
        "models_registered": len(model_inventory.list_models()),
    }


@app.get("/metrics")
def metrics() -> Response:
    return Response(content=render_prometheus_metrics(), media_type="text/plain; version=0.0.4")


@app.post("/api/v1/auth/dev-token")
def issue_dev_token(req: DevTokenRequest) -> dict[str, str]:
    """Local development JWT issuer; strictly disabled outside local dev environments."""
    if settings.app_env != "local" or not settings.enable_dev_auth:
        raise AuthenticationError("Development token issuance is disabled in this environment")
    token = create_access_token(subject=req.subject, tenant_id=req.tenant_id, roles=req.roles)
    return {"access_token": token, "token_type": "bearer"}


@app.post("/api/v1/chat")
def chat(
    req: ChatRequest,
    request: Request,
    principal: CurrentPrincipal,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> dict[str, Any]:
    require_permission(principal, "chat:use")
    cache_key = (principal.tenant_id, idempotency_key) if idempotency_key else None
    if cache_key and cache_key in _IDEMPOTENCY_CACHE:
        return _IDEMPOTENCY_CACHE[cache_key]

    guard = check_prompt_injection(req.query)
    if not guard.allowed:
        audit_logger.record(
            correlation_id=request.state.correlation_id,
            tenant_id=principal.tenant_id,
            actor=principal.subject,
            action="chat:blocked_injection",
            resource="chat",
            outcome="blocked",
        )
        return JSONResponse(
            status_code=403, content={"error": "prompt_injection_blocked", "detail": guard.reason}
        )

    rag_ans = rag_index.answer_question(req.query, principal=principal, category=req.category)
    llm_resp = model_gateway.route(
        LLMRequest(prompt=f"Question: {req.query}\nContext: {rag_ans.answer}"),
        classification=req.data_classification,
        tenant_id=principal.tenant_id,
        preferred_provider=req.preferred_provider,
    )
    audit_logger.record(
        correlation_id=request.state.correlation_id,
        tenant_id=principal.tenant_id,
        actor=principal.subject,
        action="chat:query",
        resource="rag_assistant",
        outcome="abstained" if rag_ans.abstained else "answered",
        data_classification=req.data_classification.value,
        metadata={"provider": llm_resp.provider.value, "model": llm_resp.model},
    )
    payload = {
        "answer": rag_ans.answer,
        "generated_response": llm_resp.content,
        "abstained": rag_ans.abstained,
        "confidence": rag_ans.confidence,
        "citations": [c.model_dump() for c in rag_ans.citations],
        "provider": llm_resp.provider.value,
        "model": llm_resp.model,
        "correlation_id": request.state.correlation_id,
    }
    if cache_key:
        _IDEMPOTENCY_CACHE[cache_key] = payload
    return payload


@app.post("/api/v1/search")
def search(req: SearchRequest, principal: CurrentPrincipal) -> dict[str, Any]:
    require_permission(principal, "search:read")
    hits = rag_index.search(req.query, principal=principal, category=req.category, top_k=req.top_k)
    return {"query": req.query, "count": len(hits), "results": [h.model_dump() for h in hits]}


@app.post("/api/v1/agents/run")
def run_agent(
    req: AgentRunRequest, request: Request, principal: CurrentPrincipal
) -> dict[str, Any]:
    require_permission(principal, "agents:run")
    res = supervisor_agent.run(
        task=req.task,
        principal=principal,
        correlation_id=request.state.correlation_id,
        payload=req.payload,
        approval_id=req.approval_id,
    )
    return res.model_dump()


@app.post("/api/v1/documents/process")
def process_document(
    req: DocumentProcessRequest, request: Request, principal: CurrentPrincipal
) -> dict[str, Any]:
    require_permission(principal, "documents:process")
    result = document_processor.process(req.document_id, req.content)
    audit_logger.record(
        correlation_id=request.state.correlation_id,
        tenant_id=principal.tenant_id,
        actor=principal.subject,
        action="documents:process",
        resource=req.document_id,
        outcome="review_required" if result.requires_human_review else "extracted",
    )
    return result.model_dump()


@app.post("/api/v1/fraud/score")
def score_fraud(
    txn: TransactionInput, request: Request, principal: CurrentPrincipal
) -> dict[str, Any]:
    require_permission(principal, "fraud:score")
    res = fraud_engine.score(txn)
    audit_logger.record(
        correlation_id=request.state.correlation_id,
        tenant_id=principal.tenant_id,
        actor=principal.subject,
        action="fraud:score",
        resource=txn.transaction_id,
        outcome=res.risk_band,
        data_classification="confidential",
    )
    return res.model_dump()


@app.get("/api/v1/models")
def list_models(principal: CurrentPrincipal) -> dict[str, Any]:
    require_permission(principal, "models:read")
    return {
        "models": [m.model_dump() for m in model_inventory.list_models()],
        "fraud_baseline_metrics": fraud_engine.evaluation_metrics,
        "gateway_cost_summary": cost_tracker.summary(),
    }


@app.post("/api/v1/models/evaluate")
def evaluate_models(request: Request, principal: CurrentPrincipal) -> dict[str, Any]:
    require_permission(principal, "evaluations:run")
    report = run_platform_evaluation()
    audit_logger.record(
        correlation_id=request.state.correlation_id,
        tenant_id=principal.tenant_id,
        actor=principal.subject,
        action="models:evaluate",
        resource="platform_eval_suite",
        outcome="passed" if report.passed_quality_gates else "failed",
    )
    return report.model_dump()


@app.get("/api/v1/audit/events")
def get_audit_events(principal: CurrentPrincipal) -> dict[str, Any]:
    require_permission(principal, "audit:read")
    events = audit_logger.list_events(tenant_id=principal.tenant_id)
    return {
        "chain_valid": audit_logger.verify_chain(),
        "count": len(events),
        "events": [e.model_dump() for e in events],
    }


@app.get("/api/v1/approvals")
def list_approvals(principal: CurrentPrincipal) -> dict[str, Any]:
    items = approval_manager.list_all(tenant_id=principal.tenant_id)
    return {"approvals": [i.model_dump() for i in items]}


@app.post("/api/v1/approvals/{approval_id}/decide")
def decide_approval(
    approval_id: str,
    req: ApprovalDecisionRequest,
    request: Request,
    principal: CurrentPrincipal,
) -> dict[str, Any]:
    decided = approval_manager.decide(
        approval_id, principal=principal, approve=req.approve, notes=req.notes
    )
    audit_logger.record(
        correlation_id=request.state.correlation_id,
        tenant_id=principal.tenant_id,
        actor=principal.subject,
        action="approvals:decide",
        resource=approval_id,
        outcome=decided.status.value,
    )
    return decided.model_dump()


@app.get("/api/v1/vendors")
def list_vendors(principal: CurrentPrincipal) -> dict[str, Any]:
    require_permission(principal, "models:read")
    return {"vendors": [v.model_dump() for v in get_vendor_scorecards()]}


@app.get("/api/v1/prompts")
def list_prompts(principal: CurrentPrincipal) -> dict[str, Any]:
    require_permission(principal, "models:read")
    return {"prompts": [p.model_dump() for p in prompt_registry.list_prompts()]}
