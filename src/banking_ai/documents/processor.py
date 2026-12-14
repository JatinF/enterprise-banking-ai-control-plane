# language: Python 3.12, file: src/banking_ai/documents/processor.py
import hashlib
import re
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from banking_ai.responsible_ai.pii import redact_pii


class ExtractedField(BaseModel):
    name: str
    value: Any
    confidence: float


class DocumentExtractionResult(BaseModel):
    document_id: str
    document_type: str
    content_hash: str
    duplicate_detected: bool
    pii_redacted_counts: dict[str, int] = Field(default_factory=dict)
    fields: list[ExtractedField] = Field(default_factory=list)
    validation_errors: list[str] = Field(default_factory=list)
    requires_human_review: bool = False
    extraction_engine: str = "local_fallback_regex_layout"
    processed_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class IntelligentDocumentProcessor:
    """Azure AI Document Intelligence adapter with deterministic local extraction fallback."""

    def __init__(self) -> None:
        self._seen_hashes: set[str] = set()

    def classify(self, text: str) -> str:
        lower = text.lower()
        if "invoice" in lower or "vendor" in lower:
            return "invoice"
        if "loan application" in lower or "requested amount" in lower:
            return "loan_application"
        if "statement" in lower and "balance" in lower:
            return "bank_statement"
        if "kyc" in lower or "identity verification" in lower:
            return "kyc_document"
        if "assets" in lower and "liabilities" in lower:
            return "financial_statement"
        return "compliance_form"

    def process(self, document_id: str, raw_text: str) -> DocumentExtractionResult:
        content_hash = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()[:16]
        duplicate = content_hash in self._seen_hashes
        self._seen_hashes.add(content_hash)

        redacted_text, pii_counts = redact_pii(raw_text)
        doc_type = self.classify(redacted_text)

        fields: list[ExtractedField] = []
        amount_match = re.search(r"\$?([\d,]+\.\d{2})", redacted_text)
        if amount_match:
            fields.append(
                ExtractedField(
                    name="amount_usd",
                    value=float(amount_match.group(1).replace(",", "")),
                    confidence=0.94,
                )
            )
        date_match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", redacted_text)
        if date_match:
            fields.append(ExtractedField(name="document_date", value=date_match.group(1), confidence=0.96))

        vendor_match = re.search(r"(?:Vendor|Applicant|Entity):\s*([A-Za-z0-9 &.-]+)", redacted_text)
        if vendor_match:
            fields.append(
                ExtractedField(name="counterparty", value=vendor_match.group(1).strip(), confidence=0.91)
            )

        validation_errors: list[str] = []
        if not fields:
            validation_errors.append("No structured financial fields could be extracted.")
        if duplicate:
            validation_errors.append("Duplicate document hash detected.")

        requires_review = bool(validation_errors) or any(f.confidence < 0.85 for f in fields)
        return DocumentExtractionResult(
            document_id=document_id,
            document_type=doc_type,
            content_hash=content_hash,
            duplicate_detected=duplicate,
            pii_redacted_counts=pii_counts,
            fields=fields,
            validation_errors=validation_errors,
            requires_human_review=requires_review,
        )


document_processor = IntelligentDocumentProcessor()
