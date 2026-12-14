# language: Python 3.12, file: scripts/generate_synthetic_data.py
"""Generate 100% synthetic banking transactions, policies, and evaluation datasets."""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYNTH_DIR = ROOT / "data" / "synthetic"
EVAL_DIR = ROOT / "data" / "evaluation_datasets"


def generate_transactions(n: int = 500, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    channels = ["ach", "wire", "card_present", "card_not_present", "mobile_transfer"]
    countries = ["US", "GB", "CA", "DE", "SG", "NG", "RU"]
    records = []
    for i in range(n):
        amount = round(rng.lognormvariate(5.2, 1.3), 2)
        channel = rng.choice(channels)
        country = rng.choices(countries, weights=[60, 10, 10, 8, 6, 3, 3])[0]
        velocity_24h = rng.randint(1, 15)
        is_new_device = rng.random() < 0.18
        risk_signal = (
            (amount > 8000) * 0.35
            + (country in {"NG", "RU"}) * 0.3
            + (velocity_24h > 8) * 0.25
            + is_new_device * 0.2
            + (channel == "wire") * 0.15
        )
        is_fraud = 1 if (risk_signal + rng.uniform(-0.15, 0.15)) > 0.65 else 0
        records.append(
            {
                "transaction_id": f"SYN-TXN-{i + 1:06d}",
                "account_id": f"SYN-ACCT-{rng.randint(1000, 9999)}",
                "amount_usd": amount,
                "channel": channel,
                "country": country,
                "velocity_24h": velocity_24h,
                "is_new_device": is_new_device,
                "merchant_risk_score": round(rng.uniform(0.05, 0.95), 3),
                "is_fraud": is_fraud,
            }
        )
    return records


def generate_eval_dataset() -> list[dict]:
    return [
        {
            "id": "eval-kyc-1",
            "category": "KYC",
            "query": "What is required for customer identity verification under KYC?",
            "expected_doc_id": "pol-kyc-001",
            "expected_keywords": ["two independent", "Enhanced Due Diligence"],
        },
        {
            "id": "eval-aml-1",
            "category": "AML",
            "query": "When must a transaction be flagged for AML SAR escalation?",
            "expected_doc_id": "pol-aml-001",
            "expected_keywords": ["10,000", "30 calendar days"],
        },
        {
            "id": "eval-lend-1",
            "category": "Lending",
            "query": "Can AI autonomously approve loans?",
            "expected_doc_id": "pol-lend-001",
            "expected_keywords": ["prohibited", "Human underwriting"],
        },
        {
            "id": "eval-priv-1",
            "category": "Privacy",
            "query": "Which LLM endpoints can process Restricted financial data?",
            "expected_doc_id": "pol-priv-001",
            "expected_keywords": ["Azure OpenAI", "Ollama"],
        },
        {
            "id": "eval-abstain-1",
            "category": "OutOfScope",
            "query": "What is the current stock price of Acme Quantum Rockets?",
            "expected_doc_id": None,
            "expected_abstain": True,
        },
    ]


def main() -> None:
    SYNTH_DIR.mkdir(parents=True, exist_ok=True)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)

    txns = generate_transactions()
    (SYNTH_DIR / "synthetic_transactions.json").write_text(json.dumps(txns, indent=2), encoding="utf-8")

    evals = generate_eval_dataset()
    (EVAL_DIR / "rag_policy_eval.json").write_text(json.dumps(evals, indent=2), encoding="utf-8")
    print(f"Generated {len(txns)} synthetic transactions and {len(evals)} RAG evaluation cases.")


if __name__ == "__main__":
    main()
