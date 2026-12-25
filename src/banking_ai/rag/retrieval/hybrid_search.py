# language: Python 3.12, file: src/banking_ai/rag/retrieval/hybrid_search.py
import math

from pydantic import BaseModel, Field

from banking_ai.authorization.rbac import can_access_classification
from banking_ai.core.enums import DataClassification, Role
from banking_ai.identity.auth import Principal
from banking_ai.rag.embeddings.embedder import DeterministicHashEmbedder, cosine_similarity
from banking_ai.rag.ingestion.pipeline import DocumentChunk, IngestionPipeline, PolicyDocument


class Citation(BaseModel):
    doc_id: str
    chunk_id: str
    title: str
    category: str
    score: float
    excerpt: str


class RAGAnswer(BaseModel):
    query: str
    answer: str
    abstained: bool
    confidence: float
    citations: list[Citation] = Field(default_factory=list)
    retrieval_mode: str = "hybrid_local_pgvector_emulated"


class HybridRAGIndex:
    """Hybrid BM25 + vector retrieval with ACL enforcement, tenant isolation, and abstention."""

    def __init__(self, confidence_threshold: float = 0.15) -> None:
        self._chunks: list[DocumentChunk] = []
        self._embedder = DeterministicHashEmbedder()
        self._pipeline = IngestionPipeline()
        self._confidence_threshold = confidence_threshold

    def index_document(self, doc: PolicyDocument) -> int:
        chunks = self._pipeline.ingest(doc)
        self._chunks.extend(chunks)
        return len(chunks)

    def _bm25_score(self, query_tokens: set[str], text: str) -> float:
        doc_tokens = [t.strip(".,!?;:()[]{}\"'").lower() for t in text.split() if t.strip()]
        if not doc_tokens or not query_tokens:
            return 0.0
        matches = sum(1 for t in doc_tokens if t in query_tokens)
        return matches / (math.sqrt(len(doc_tokens)) + 1.0)

    def search(
        self,
        query: str,
        *,
        principal: Principal,
        category: str | None = None,
        top_k: int = 5,
    ) -> list[Citation]:
        query_vec = self._embedder.embed(query)
        query_tokens = {
            t.strip(".,!?;:()[]{}\"'").lower()
            for t in query.split()
            if len(t.strip(".,!?;:()[]{}\"'")) > 2
        }

        scored: list[tuple[float, DocumentChunk]] = []
        for chunk in self._chunks:
            if chunk.tenant_id != principal.tenant_id:
                continue
            if category and chunk.category.lower() != category.lower():
                continue
            if not can_access_classification(principal, chunk.classification):
                continue
            if Role.PLATFORM_ADMIN not in principal.roles and not (
                set(principal.roles) & set(chunk.allowed_roles)
            ):
                continue

            bm25 = self._bm25_score(query_tokens, f"{chunk.title} {chunk.category} {chunk.text}")
            vec = max(0.0, cosine_similarity(query_vec, chunk.embedding))
            hybrid = 0.65 * bm25 + 0.35 * vec
            if hybrid > 0.0:
                scored.append((hybrid, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        seen_docs: set[str] = set()
        results: list[Citation] = []
        for score, chunk in scored:
            if chunk.chunk_id in seen_docs:
                continue
            seen_docs.add(chunk.chunk_id)
            results.append(
                Citation(
                    doc_id=chunk.doc_id,
                    chunk_id=chunk.chunk_id,
                    title=chunk.title,
                    category=chunk.category,
                    score=round(score, 4),
                    excerpt=chunk.text[:220],
                )
            )
            if len(results) >= top_k:
                break
        return results

    def answer_question(
        self,
        query: str,
        *,
        principal: Principal,
        category: str | None = None,
        top_k: int = 3,
    ) -> RAGAnswer:
        citations = self.search(query, principal=principal, category=category, top_k=top_k)
        if not citations or citations[0].score < self._confidence_threshold:
            return RAGAnswer(
                query=query,
                answer=(
                    "Insufficient authorized policy evidence was found to answer this question "
                    "reliably. Escalate to Compliance or refine the query."
                ),
                abstained=True,
                confidence=citations[0].score if citations else 0.0,
                citations=[],
            )

        top = citations[0]
        answer = (
            f"Based on {top.title} ({top.category}, doc_id={top.doc_id}): {top.excerpt}"
        )
        return RAGAnswer(
            query=query,
            answer=answer,
            abstained=False,
            confidence=top.score,
            citations=citations,
        )


def load_default_synthetic_policies(index: HybridRAGIndex) -> int:
    """Seed all 8 synthetic banking policy categories."""
    docs = [
        PolicyDocument(
            doc_id="pol-kyc-001",
            title="Customer Identification Program (KYC) Standard",
            category="KYC",
            content=(
                "All new retail and commercial banking customers must undergo identity verification "
                "using two independent synthetic verification sources before account activation. "
                "Enhanced Due Diligence (EDD) is mandatory for high-risk jurisdictions."
            ),
        ),
        PolicyDocument(
            doc_id="pol-aml-001",
            title="Anti-Money Laundering (AML) Transaction Monitoring Policy",
            category="AML",
            content=(
                "Transactions exceeding USD 10,000 or exhibiting structuring patterns across 24 hours "
                "must be flagged for AML analyst review and potential Suspicious Activity Report "
                "(SAR) escalation within 30 calendar days."
            ),
        ),
        PolicyDocument(
            doc_id="pol-lend-001",
            title="Commercial & Retail Lending Underwriting Guidelines",
            category="Lending",
            content=(
                "Automated AI systems may assist with document extraction and risk summarization, "
                "but autonomous loan approval or adverse credit decisions are strictly prohibited. "
                "Human underwriting sign-off is required for all credit decisions."
            ),
        ),
        PolicyDocument(
            doc_id="pol-fraud-001",
            title="Internal Fraud Escalation and Review Procedure",
            category="Fraud",
            content=(
                "Synthetic transaction risk scores above 0.75 trigger immediate queuing for human "
                "fraud operations review. Automated permanent account closure is prohibited without "
                "Tier-2 analyst confirmation."
            ),
        ),
        PolicyDocument(
            doc_id="pol-ops-001",
            title="Banking Operations Standard Operating Manual",
            category="Operations",
            content=(
                "Operational exceptions require dual-control approval, correlation ID tracking, "
                "and immutable audit logging prior to settlement reconciliation."
            ),
        ),
        PolicyDocument(
            doc_id="pol-cyber-001",
            title="Enterprise Information Security & Zero-Trust Policy",
            category="Cybersecurity",
            content=(
                "All AI workloads must authenticate via Microsoft Entra ID and Azure Managed Identity. "
                "Secrets must be stored in Azure Key Vault and network traffic routed over Azure Private Link."
            ),
        ),
        PolicyDocument(
            doc_id="pol-priv-001",
            title="Financial Data Handling and Privacy Policy",
            category="Privacy",
            content=(
                "Restricted and Confidential financial data may only be processed by enterprise-approved "
                "LLM endpoints with zero data retention (Azure OpenAI or private Ollama). PII must be "
                "redacted prior to indexing or logging."
            ),
        ),
        PolicyDocument(
            doc_id="pol-comp-001",
            title="Model Risk Management & Regulatory Control Framework",
            category="Compliance",
            classification=DataClassification.CONFIDENTIAL,
            allowed_roles=[Role.COMPLIANCE_OFFICER, Role.MODEL_VALIDATOR, Role.RISK_ANALYST, Role.PLATFORM_ADMIN],
            content=(
                "All high-risk AI models must maintain an up-to-date model inventory record, "
                "independent validation report, SHAP explainability artifacts, and continuous drift monitoring."
            ),
        ),
    ]
    total_chunks = 0
    for doc in docs:
        total_chunks += index.index_document(doc)
    return total_chunks


rag_index = HybridRAGIndex()
load_default_synthetic_policies(rag_index)
