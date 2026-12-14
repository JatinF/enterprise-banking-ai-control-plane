# language: Python 3.12, file: scripts/generate_evidence_report.py
"""Compile a governance and audit evidence bundle for Model Risk Management."""

import json
from pathlib import Path

from banking_ai.audit.logger import audit_logger
from banking_ai.evaluation.factory import run_platform_evaluation
from banking_ai.fraud.inference.scorer import fraud_engine
from banking_ai.governance.model_inventory.registry import model_inventory
from banking_ai.governance.vendor_risk.evaluator import get_vendor_scorecards


def main() -> None:
    bundle = {
        "evaluation": run_platform_evaluation().model_dump(),
        "fraud_model_metrics": fraud_engine.evaluation_metrics,
        "model_inventory": [m.model_dump() for m in model_inventory.list_models()],
        "vendor_scorecards": [v.model_dump() for v in get_vendor_scorecards()],
        "audit_chain_valid": audit_logger.verify_chain(),
    }
    out = Path(__file__).resolve().parents[1] / "docs" / "governance" / "evidence_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(bundle, indent=2), encoding="utf-8")
    print(f"Evidence report written to {out}")


if __name__ == "__main__":
    main()
