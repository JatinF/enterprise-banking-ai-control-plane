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

## Enterprise Architecture

![Enterprise Banking AI Control Plane — Azure Native Architecture](docs/architecture/azure-native-architecture.svg)

> **Editable Diagram Sources**: [Draw.io (Azure Native)](docs/architecture/azure-native-architecture.drawio) · [Excalidraw](docs/architecture/enterprise-banking-ai-platform.excalidraw)

The platform separates responsibilities across four distinct planes: **Application Plane**, **Enterprise Data Plane**, **AI Governance Plane**, and **Platform Control Plane**.

```mermaid
flowchart TB
    subgraph Users["Enterprise Users"]
        U1["Banking Operations"]
        U2["Risk & Fraud Analysts"]
        U3["Compliance & Model Validators"]
        U4["Employees"]
    end

    subgraph AppPlane["Application Plane"]
        Portal["React + TypeScript Enterprise Portal (14 Views)"]
        APIM["Azure API Management Gateway"]
        Entra["Microsoft Entra ID / JWT / RBAC"]
        API["FastAPI Enterprise AI API Gateway"]

        subgraph Capabilities["AI Capabilities"]
            RAG["Hybrid RAG Engine\n(BM25 + Vector + ACL + Abstention)"]
            IDP["Intelligent Document Processing\n(Azure Doc Intel + Local Fallback)"]
            Fraud["Fraud Detection & Risk ML\n(Explainable Scoring + Rules)"]
        end

        Agents["Agentic AI Orchestration\n(Supervisor + Specialized Agents)"]
        MCP["Governed MCP Gateway\n(12 Allowlisted Tools · Policy · HITL Approval)"]
        ModelGW["Multi-LLM Model Gateway\n(Classification-Aware Routing · Circuit Breakers · Cost)"]

        subgraph Providers["LLM Providers"]
            AOAI["Azure OpenAI"]
            Ollama["Ollama (Local)"]
            Bedrock["AWS Bedrock"]
            Ext["Anthropic / OpenAI / Gemini / Mistral"]
        end
    end

    subgraph DataPlane["Enterprise Data Plane"]
        Search["Azure AI Search / pgvector"]
        Lakehouse["ADLS Gen2 · Databricks · Delta Lake\n(Bronze / Silver / Gold / Quarantine)"]
        DB["PostgreSQL · Redis · Event Hubs"]
    end

    subgraph GovPlane["AI Governance Plane"]
        MRM["Model Inventory & Risk Classification"]
        Val["Independent Validation & Vendor Risk"]
        PromptReg["Versioned Prompt Registry & Evals"]
        HITL["Human Approval Center"]
        Audit["Tamper-Evident SHA-256 Audit Chain"]
    end

    subgraph CtrlPlane["Platform Control Plane"]
        MLOps["Azure ML · MLflow · OpenTelemetry · Prometheus"]
        Infra["Terraform · AKS · Helm · Argo CD · GitHub Actions"]
        Sec["Azure Key Vault · Managed Identity · Private Link · OPA"]
    end

    Users --> Portal --> APIM --> Entra --> API
    API --> RAG
    API --> IDP
    API --> Fraud
    RAG --> Agents
    IDP --> Agents
    Fraud --> Agents
    Agents --> MCP --> ModelGW
    ModelGW --> AOAI
    ModelGW --> Ollama
    ModelGW --> Bedrock
    ModelGW --> Ext

    RAG -.-> Search
    IDP -.-> Lakehouse
    Fraud -.-> Lakehouse
    API -.-> DB

    MCP -.-> HITL
    MCP -.-> Audit
    ModelGW -.-> MRM
    API -.-> GovPlane
    AppPlane -.-> CtrlPlane
```

### Plane Breakdown

- **Application Plane**: React/TypeScript Enterprise Portal, Azure APIM, Microsoft Entra ID/RBAC, FastAPI Gateway, Hybrid RAG, Intelligent Document Processing, Fraud Risk ML, Agentic Orchestration, Governed MCP Gateway (12 tools), and Multi-LLM Model Gateway.
- **Enterprise Data Plane**: Azure AI Search (with local pgvector-emulated mode), Medallion Data Lakehouse (Bronze, Silver, Gold, Quarantine + OpenLineage), PostgreSQL, Redis, and Event Hubs.
- **AI Governance Plane**: Model Inventory & Risk Classification, Independent Validation, Weighted Multi-Vendor Risk Scorecards, Versioned Prompt Registry, Human Approval Center, and SHA-256 hash-chained Audit Log.
- **Platform Control Plane**: Azure ML, MLflow, OpenTelemetry, Prometheus/Grafana, Terraform, AKS, Helm, Argo CD, GitHub Actions CI/CD, Key Vault, Managed Identity, Private Link, and OPA/Rego policy guardrails.

Editable Excalidraw diagram: [enterprise-banking-ai-platform.excalidraw](docs/architecture/enterprise-banking-ai-platform.excalidraw)  
Verification & status matrix: [implementation_status.md](docs/implementation_status.md)

## License

Apache 2.0
