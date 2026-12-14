# language: Python 3.12, file: tests/unit/test_rag_and_idp.py
from pathlib import Path

from banking_ai.core.enums import Role
from banking_ai.documents.processor import IntelligentDocumentProcessor
from banking_ai.fraud.inference.scorer import TransactionInput, fraud_engine
from banking_ai.identity.auth import Principal
from banking_ai.rag.retrieval.hybrid_search import rag_index
from pipelines.ingestion.lakehouse_pipeline import run_local_lakehouse


def test_rag_acl_and_abstention() -> None:
    employee = Principal(subject="emp-1", tenant_id="tenant-retail-bank", roles=[Role.EMPLOYEE])
    compliance = Principal(subject="comp-1", tenant_id="tenant-retail-bank", roles=[Role.COMPLIANCE_OFFICER])

    # Confidential compliance doc should not be returned to basic employee
    emp_hits = rag_index.search("Model Risk Management SHAP drift", principal=employee, category="Compliance")
    comp_hits = rag_index.search("Model Risk Management SHAP drift", principal=compliance, category="Compliance")
    assert len(emp_hits) == 0
    assert len(comp_hits) >= 1

    # Out-of-scope query must abstain
    abstain_ans = rag_index.answer_question("What is the weather on Mars?", principal=compliance)
    assert abstain_ans.abstained is True


def test_idp_extraction_pii_redaction_and_duplicate() -> None:
    proc = IntelligentDocumentProcessor()
    sample = "Invoice from Vendor: Acme Cloud Ltd on 2026-10-01 for $12,450.00. Contact: alice@example.com SSN 123-45-6789"
    res1 = proc.process("doc-inv-1", sample)
    assert res1.document_type == "invoice"
    assert res1.duplicate_detected is False
    assert "ssn" in res1.pii_redacted_counts
    assert any(f.name == "amount_usd" and f.value == 12450.0 for f in res1.fields)

    res2 = proc.process("doc-inv-2", sample)
    assert res2.duplicate_detected is True
    assert res2.requires_human_review is True


def test_fraud_scoring_and_lakehouse(tmp_path: Path) -> None:
    high_risk_txn = TransactionInput(
        transaction_id="SYN-999",
        account_id="SYN-ACCT-1",
        amount_usd=25000.0,
        channel="wire",
        country="NG",
        velocity_24h=12,
        is_new_device=True,
        merchant_risk_score=0.92,
    )
    score = fraud_engine.score(high_risk_txn)
    assert score.risk_band == "high"
    assert score.human_review_required is True
    assert "AMOUNT_EXCEEDS_10K_THRESHOLD" in score.rule_triggers

    lineage = run_local_lakehouse(
        [
            {"transaction_id": "T1", "amount_usd": 100.0, "channel": "ach"},
            {"transaction_id": "T2", "amount_usd": -5.0, "channel": "wire"},
        ],
        tmp_path,
    )
    assert lineage["silver_count"] == 1
    assert lineage["quarantine_count"] == 1
