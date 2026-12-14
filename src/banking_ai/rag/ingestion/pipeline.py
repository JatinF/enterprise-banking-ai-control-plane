# language: Python 3.12, file: src/banking_ai/rag/ingestion/pipeline.py
from datetime import UTC, datetime
from uuid import uuid4

from pydantic import BaseModel, Field

from banking_ai.core.enums import DataClassification, Role
from banking_ai.rag.embeddings.embedder import DeterministicHashEmbedder
from banking_ai.responsible_ai.pii import detect_pii, redact_pii


class PolicyDocument(BaseModel):
    doc_id: str = Field(default_factory=lambda: f"doc-{uuid4().hex[:8]}")
    title: str
    category: str
    tenant_id: str = "tenant-retail-bank"
    classification: DataClassification = DataClassification.INTERNAL
    allowed_roles: list[Role] = Field(
        default_factory=lambda: [
            Role.EMPLOYEE,
            Role.OPERATIONS,
            Role.RISK_ANALYST,
            Role.COMPLIANCE_OFFICER,
            Role.MODEL_VALIDATOR,
            Role.PLATFORM_ADMIN,
        ]
    )
    content: str
    source_format: str = "markdown"
    version: str = "1.0.0"
    ingested_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class DocumentChunk(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    category: str
    tenant_id: str
    classification: DataClassification
    allowed_roles: list[Role]
    text: str
    embedding: list[float]
    pii_redacted: bool = False
    lineage_id: str = ""


class IngestionPipeline:
    """Enterprise ingestion: validation -> malware hook -> PII redaction -> chunking -> embedding -> lineage."""

    SUPPORTED_FORMATS = {"pdf", "docx", "html", "markdown", "csv", "json", "txt"}

    def __init__(self, chunk_size_words: int = 80, chunk_overlap_words: int = 15) -> None:
        self._chunk_size = chunk_size_words
        self._chunk_overlap = chunk_overlap_words
        self._embedder = DeterministicHashEmbedder()

    def scan_malware_hook(self, content: str) -> bool:
        # Simulated AV/EDR hook; blocks EICAR test signature
        return "EICAR-STANDARD-ANTIVIRUS-TEST-FILE" not in content

    def ingest(self, doc: PolicyDocument) -> list[DocumentChunk]:
        if doc.source_format.lower() not in self.SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported document format: {doc.source_format}")
        if not self.scan_malware_hook(doc.content):
            raise ValueError(f"Malware scan failed for document {doc.doc_id}")

        pii_findings = detect_pii(doc.content)
        clean_text, _ = redact_pii(doc.content) if pii_findings else (doc.content, {})

        words = clean_text.split()
        chunks: list[DocumentChunk] = []
        lineage_id = f"lin-{uuid4().hex[:10]}"

        step = max(1, self._chunk_size - self._chunk_overlap)
        for idx in range(0, max(1, len(words)), step):
            segment = " ".join(words[idx : idx + self._chunk_size]).strip()
            if not segment:
                continue
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{doc.doc_id}-c{len(chunks)}",
                    doc_id=doc.doc_id,
                    title=doc.title,
                    category=doc.category,
                    tenant_id=doc.tenant_id,
                    classification=doc.classification,
                    allowed_roles=doc.allowed_roles,
                    text=segment,
                    embedding=self._embedder.embed(f"{doc.title} {doc.category} {segment}"),
                    pii_redacted=bool(pii_findings),
                    lineage_id=lineage_id,
                )
            )
            if idx + self._chunk_size >= len(words):
                break
        return chunks
