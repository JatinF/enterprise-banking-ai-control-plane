# Enterprise Banking AI Control Plane

Enterprise banking AI reference platform demonstrating how a regulated financial institution can securely adopt, evaluate, deploy, govern, and operate artificial intelligence across multiple business functions using **100% synthetic financial data**.

## Core Capabilities

1. **Banking Knowledge Assistant (Hybrid RAG)** — BM25 + vector hybrid retrieval, document-level RBAC, tenant isolation, PII redaction, source citations, and confidence-based abstention across 8 synthetic banking policy categories.
2. **Intelligent Document Processing (IDP)** — Document classification, structured field extraction, duplicate detection, PII redaction, and human review queuing.
3. **Fraud Detection & Risk Decision Support** — Explainable Logistic Regression + Isolation Forest + rule engine with feature-level attributions, PR-AUC/ROC-AUC tracking, and human-review-only recommendations.
4. **Governed Enterprise Agentic AI & MCP** — Supervisor + specialized agents executing 12 allowlisted MCP tools with RBAC, data-classification enforcement, human-in-the-loop (HITL) approval gates, and hash-chained audit logging.
5. **Model Risk Management (MRM), Vendor Risk & LLMOps** — Model inventory & lifecycle, weighted multi-vendor risk scorecards, versioned prompt registry, prompt-injection guardrails, and CI-enforced evaluation gates.

## Quickstart (Local Profile — No Azure Credentials Required)

```bash
make bootstrap
make generate-data
make test
make evaluate
make evidence
```

Start the FastAPI gateway locally:

```bash
uvicorn apps.api.main:app --reload --port 8000
```

## Architecture

See [enterprise-banking-ai-platform.excalidraw](docs/architecture/enterprise-banking-ai-platform.excalidraw) and [implementation_status.md](docs/implementation_status.md).

## License

Apache 2.0
